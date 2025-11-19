"""generative_agents.agent模块，定义智能体的核心行为和决策系统"""

import os
import math
import random
import datetime

from modules import memory, prompt, utils
from modules.model.llm_model import create_llm_model
from modules.memory.associate import Concept
from modules.medical_rag import MedicalRAG




class Agent:
    """
    智能体类，代表虚拟小镇中的一个角色
    负责管理智能体的记忆、决策、行动和交互等行为
    """
    def __init__(self, config, maze, conversation, logger):
        """
        初始化智能体实例
        
        参数:
            config: 智能体配置字典，包含名称、属性、记忆等信息
            maze: 地图实例，提供环境信息和导航功能
            conversation: 全局对话历史记录字典
            logger: 日志记录器
        """
        self.name = config["name"]  # 智能体名称
        self.maze = maze  # 地图引用
        self.conversation = conversation  # 对话历史引用
        self._llm = None  # 大语言模型实例，初始为空
        self.logger = logger  # 日志记录器
        self.role = config.get("role", "normal")  # 添加默认值为“normal”的角色字段

        # 加载智能体配置
        self.percept_config = config["percept"]  # 感知配置
        self.think_config = config["think"]  # 思考配置
        self.chat_iter = config["chat_iter"]  # 对话轮次

        #如果这是医生，则初始化医疗RAG
        self.medical_rag = None
        if self.role == "doctor":  
            self.medical_rag = MedicalRAG(
                embedding_config=config["associate"]["embedding"],
                data_path="generative_agents/data"
            )

        # 初始化记忆系统
        # 空间记忆：存储位置和导航信息
        self.spatial = memory.Spatial(**config["spatial"])
        # 日程记忆：管理智能体的计划和时间表
        self.schedule = memory.Schedule(**config["schedule"])
        # 联想记忆：管理智能体的长期记忆和关联
        self.associate = memory.Associate(
            os.path.join(config["storage_root"], "associate"), **config["associate"]
        )
        # 初始化概念列表和对话历史
        self.concepts, self.chats = [], config.get("chats", [])

        # 初始化提示语生成器
        self.scratch = prompt.Scratch(self.name, config["currently"], config["scratch"])

        # 初始化状态信息
        status = {"poignancy": 0}  # 情感强度，用于触发反思
        self.status = utils.update_dict(status, config.get("status", {}))
        self.plan = config.get("plan", {})  # 当前计划

        # 记录上次状态记录的时间
        self.last_record = utils.get_timer().daily_duration()

        # 设置初始行动和事件
        if "action" in config:
            # 如果配置中已有行动，从配置加载
            self.action = memory.Action.from_dict(config["action"])
            # 在对应地址随机选择一个位置
            tiles = self.maze.get_address_tiles(self.get_event().address)
            config["coord"] = random.choice(list(tiles))
        else:
            # 否则，基于初始位置创建默认行动
            tile = self.maze.tile_at(config["coord"])
            address = tile.get_address("game_object", as_list=True)
            self.action = memory.Action(
                memory.Event(self.name, address=address),  # 智能体事件
                memory.Event(address[-1], address=address),  # 对象事件
            )

        # 更新地图中的位置
        self.coord, self.path = None, None
        self.move(config["coord"], config.get("path"))
        if self.coord is None:
            self.coord = config["coord"]

    def abstract(self):
        """
        生成智能体状态的摘要描述
        
        返回:
            包含智能体当前状态信息的字典
        """
        # 构建基本信息字典
        des = {
            "name": self.name,  # 名称
            "currently": self.scratch.currently,  # 当前活动描述
            "tile": self.maze.tile_at(self.coord).abstract(),  # 当前位置信息
            "status": self.status,  # 状态信息
            "concepts": {c.node_id: c.abstract() for c in self.concepts},  # 概念列表
            "chats": self.chats,  # 对话历史
            "action": self.action.abstract(),  # 当前行动
            "associate": self.associate.abstract(),  # 记忆联想网络
        }
        # 如果有日程安排，添加到摘要中
        if self.schedule.scheduled():
            des["schedule"] = self.schedule.abstract()
        # 如果LLM可用，添加模型使用情况
        if self.llm_available():
            des["llm"] = self._llm.get_summary()
        # 不再添加路径信息，避免日志过大
        # if self.plan.get("path"):
        #     des["path"] = "-".join(
        #         ["{},{}".format(c[0], c[1]) for c in self.plan["path"]]
        #     )
        return des

    def __str__(self):
        """
        生成智能体的字符串表示
        
        返回:
            格式化的智能体状态描述
        """
        return utils.dump_dict(self.abstract())

    def reset(self, keys):
        """
        重置智能体状态，初始化LLM模型
        
        参数:
            keys: API密钥字典，用于初始化大语言模型
        """
        # 如果思考模式为LLM且尚未初始化模型，则创建LLM模型
        if self.think_config["mode"] == "llm" and not self._llm:
            self._llm = create_llm_model(**self.think_config["llm"], keys=keys)

    def completion(self, func_hint, *args, **kwargs):
        """
        调用提示语模板并使用LLM完成任务
        
        参数:
            func_hint: 提示语函数名称提示（不含"prompt_"前缀）
            *args, **kwargs: 传递给提示语函数的参数
        返回:
            LLM生成的结果或失败时的默认值
        """
        # 检查提示语函数是否存在
        assert hasattr(
            self.scratch, "prompt_" + func_hint
        ), "Can not find func prompt_{} from scratch".format(func_hint)
        
        # 获取提示语函数
        func = getattr(self.scratch, "prompt_" + func_hint)
        # 调用提示语函数生成提示文本
        prompt = func(*args, **kwargs)
        # 设置日志标题和消息
        title, msg = "{}.{}".format(self.name, func_hint), {}
        
        # 如果LLM可用，调用LLM完成任务
        if self.llm_available():
            self.logger.info("{} -> {}".format(self.name, func_hint))
            # 调用LLM生成输出
            output = self._llm.completion(**prompt, caller=func_hint)
            # 获取LLM的所有响应（可能多次尝试）
            responses = self._llm.meta_responses
            # 记录提示语和响应
            msg = {"<PROMPT>": "\n" + prompt["prompt"] + "\n"}
            msg.update(
                {
                    "<RESPONSE[{}/{}]>".format(idx+1, len(responses)): "\n" + r + "\n"
                    for idx, r in enumerate(responses)
                }
            )
        else:
            # 如果LLM不可用，使用备用输出
            output = prompt.get("failsafe")
        
        # 记录最终输出
        msg["<OUTPUT>"] = "\n" + str(output) + "\n"
        self.logger.debug(utils.block_msg(title, msg))
        return output

    def think(self, status, agents):
        """
        智能体的核心思考方法，决定下一步行动
        
        参数:
            status: 智能体当前状态字典，包含位置和路径信息
            agents: 所有智能体的字典，用于交互和感知
        返回:
            包含行动计划的字典
        """
        # 更新位置并获取事件
        events = self.move(status["coord"], status.get("path"))
        # 获取当前日程计划
        plan, _ = self.make_schedule()

        # 如果计划是睡觉且智能体清醒，则进入睡眠状态
        if (plan["describe"] == "sleeping" or "睡" in plan["describe"]) and self.is_awake():
            self.logger.info("{} is going to sleep...".format(self.name))
            # 查找睡觉的位置
            address = self.spatial.find_address("睡觉", as_list=True)
            tiles = self.maze.get_address_tiles(address)
            # 随机选择一个睡觉位置
            coord = random.choice(list(tiles))
            # 移动到睡觉位置
            events = self.move(coord)
            # 创建睡眠行动
            self.action = memory.Action(
                memory.Event(self.name, "正在", "睡觉", address=address, emoji="😴"),
                memory.Event(
                    address[-1],
                    "被占用",
                    self.name,
                    address=address,
                    emoji="🛌",
                ),
                duration=plan["duration"],
                start=utils.get_timer().daily_time(plan["start"]),
            )
            
        # 如果智能体清醒，执行感知、计划和反思
        if self.is_awake():
            self.percept()  # 感知周围环境
            self.make_plan(agents)  # 制定行动计划
            self.reflect()  # 反思并更新记忆
        else:
            # 如果睡眠结束，决定下一步行动
            if self.action.finished():
                self.action = self._determine_action()

        # 收集表情符号信息，用于可视化
        emojis = {}
        if self.action:
            # 添加智能体自身的表情
            emojis[self.name] = {"emoji": self.get_event().emoji, "coord": self.coord}
        # 添加周围事件的表情
        for eve, coord in events.items():
            if eve.subject in agents:
                continue
            emojis[":".join(eve.address)] = {"emoji": eve.emoji, "coord": coord}
            
        # 更新行动计划
        self.plan = {
            "name": self.name,
            "path": self.find_path(agents),  # 计算移动路径
            "emojis": emojis,  # 表情符号
        }
        return self.plan

    def move(self, coord, path=None):
        """
        移动智能体到指定位置
        
        参数:
            coord: 目标坐标
            path: 移动路径列表（可选）
        返回:
            移动过程中收集到的事件字典
        """
        events = {}

        # 内部函数：更新位置格子上的事件
        def _update_tile(coord):
            tile = self.maze.tile_at(coord)
            if not self.action:
                return {}
            # 尝试更新格子上的事件，如果不存在则添加
            if not tile.update_events(self.get_event()):
                tile.add_event(self.get_event())
            # 更新对象事件
            obj_event = self.get_event(False)
            if obj_event:
                self.maze.update_obj(coord, obj_event)
            # 返回格子上的所有事件
            return {e: coord for e in tile.get_events()}

        # 如果已有坐标且与目标不同，需要处理离开原位置
        if self.coord and self.coord != coord:
            tile = self.get_tile()
            # 移除原位置上的智能体事件
            tile.remove_events(subject=self.name)
            # 如果原位置有游戏对象，更新其状态
            if tile.has_address("game_object"):
                addr = tile.get_address("game_object")
                self.maze.update_obj(
                    self.coord, memory.Event(addr[-1], address=addr)
                )
            # 收集原位置上的其他事件
            events.update({e: self.coord for e in tile.get_events()})
            
        # 如果没有指定路径，直接更新新位置
        if not path:
            events.update(_update_tile(coord))
            
        # 更新智能体的坐标和路径
        self.coord = coord
        self.path = path or []

        return events

    def make_schedule(self):
        """
        创建或获取智能体的日程安排
        
        如果尚未安排日程，则创建新的日程表
        否则，分解当前计划为更具体的步骤
        
        返回:
            当前计划及其详细信息的元组
        """
        if not self.schedule.scheduled():
            self.logger.info("{} is making schedule...".format(self.name))
            # 更新当前状态描述
            if self.associate.index.nodes_num > 0:
                # 清理索引，确保记忆最新
                self.associate.cleanup_index()
                # 设置检索焦点：当前计划和重要事件
                focus = [
                    f"{self.name} 在 {utils.get_timer().daily_format_cn()} 的计划。",
                    f"在 {self.name} 的生活中，重要的近期事件。",
                ]
                # 检索相关记忆
                retrieved = self.associate.retrieve_focus(focus)
                self.logger.info(
                    "{} retrieved {} concepts".format(self.name, len(retrieved))
                )
                # 如果有检索结果，更新当前状态描述
                if retrieved:
                    # 根据检索到的记忆，制定计划
                    plan = self.completion("retrieve_plan", retrieved)
                    # 提取思考内容
                    thought = self.completion("retrieve_thought", retrieved)
                    # 更新当前状态描述
                    self.scratch.currently = self.completion(
                        "retrieve_currently", plan, thought
                    )
            # 记录日程创建时间        
            self.schedule.create = utils.get_timer().get_date()
            # 确定起床时间
            wake_up = self.completion("wake_up")
            # 创建初始日程
            init_schedule = self.completion("schedule_init", wake_up)
            # 创建全天日程
            hours = [f"{i}:00" for i in range(24)]
            # 起床前的时间安排为睡觉
            seed = [(h, "睡觉") for h in hours[:wake_up]]
            # 起床后的时间先置为空
            seed += [(h, "") for h in hours[wake_up:]]
            schedule = {}
            # 尝试多次生成多样化的日程安排
            for _ in range(self.schedule.max_try):
                # 保留起床前的睡觉时间
                schedule = {h: s for h, s in seed[:wake_up]}
                # 生成起床后的日程安排
                schedule.update(
                    self.completion("schedule_daily", wake_up, init_schedule)
                )
                # 如果日程足够多样化，结束循环
                if len(set(schedule.values())) >= self.schedule.diversity:
                    break

            # 将时间字符串转换为分钟数
            def _to_duration(date_str):
                return utils.daily_duration(utils.to_date(date_str, "%H:%M"))

            # 转换所有时间点为分钟数
            schedule = {_to_duration(k): v for k, v in schedule.items()}
            # 获取所有时间点并排序
            starts = list(sorted(schedule.keys()))
            # 遍历所有时间点，计算每个活动的持续时间
            for idx, start in enumerate(starts):
                # 计算结束时间（下一个活动的开始或一天结束）
                end = starts[idx + 1] if idx + 1 < len(starts) else 24 * 60
                # 添加计划到日程表
                self.schedule.add_plan(schedule[start], end - start)
            # 记录日程创建时间
            schedule_time = utils.get_timer().time_format_cn(self.schedule.create)
            # 创建思考记录
            thought = "这是 {} 在 {} 的计划：{}".format(
                self.name, schedule_time, "；".join(init_schedule)
            )
            # 创建事件对象
            event = memory.Event(
                self.name,
                "计划",
                schedule_time,
                describe=thought,
                address=self.get_tile().get_address(),
            )
            # 添加思考概念到记忆
            self._add_concept(
                "thought",
                event,
                expire=self.schedule.create + datetime.timedelta(days=30),
            )
        # 获取当前计划
        plan, _ = self.schedule.current_plan()
        # 如果需要，分解当前计划为更具体的步骤
        if self.schedule.decompose(plan):
            # 根据当前计划生成具体步骤
            decompose_schedule = self.completion(
                "schedule_decompose", plan, self.schedule
            )
            decompose, start = [], plan["start"]
            # 将每个步骤添加到分解列表
            for describe, duration in decompose_schedule:
                decompose.append(
                    {
                        "idx": len(decompose),
                        "describe": describe,
                        "start": start,
                        "duration": duration,
                    }
                )
                # 更新开始时间
                start += duration
            # 更新计划的分解步骤
            plan["decompose"] = decompose
        return self.schedule.current_plan()

    def revise_schedule(self, event, start, duration):
        """
        修改日程安排以适应新事件
        
        参数:
            event: 新事件
            start: 开始时间
            duration: 持续时间
        """
        # 创建新的行动
        self.action = memory.Action(event, start=start, duration=duration)
        # 获取当前计划
        plan, _ = self.schedule.current_plan()
        # 如果计划已经分解，重新修改分解步骤
        if len(plan["decompose"]) > 0:
            plan["decompose"] = self.completion(
                "schedule_revise", self.action, self.schedule
            )

    
    def re_make_schedule(self,chat=None):
        self.logger.info("{} is re_plan schedule...".format(self.name))
        schedule = {}
        schedule.update(self.completion("plan_revise",chat,self.schedule))
        # 将时间字符串转换为分钟数
        def _to_duration(date_str):
            return utils.daily_duration(utils.to_date(date_str, "%H:%M"))
        # 获取当前计划及其上下文
        plan, _ = self.schedule.current_plan()
        start_str, end_str = self.schedule.plan_stamps(plan, time_format="%H:%M")
        start_s, ends = int(start_str.split(":")[0]), int(end_str.split(":")[0])
        # 转换所有时间点为分钟数
        schedule = {_to_duration(k): v for k, v in schedule.items()}
        # 获取所有时间点并排序
        starts = list(sorted(schedule.keys()))
        # 遍历所有时间点，计算每个活动的持续时间
        for idx, start in enumerate(starts,start=ends):
            # 计算结束时间（下一个活动的开始或一天结束）
            end = starts[idx + 1 - ends ] if idx + 1 - ends< len(starts) else 24 * 60
            # 添加计划到日程表 
            self.schedule.add_plan(schedule[start], end - start,start)

    
    def percept(self):
        """
        感知周围环境，收集事件和对象信息
        将重要事件添加到记忆中
        """
        # 获取感知范围内的所有位置
        scope = self.maze.get_scope(self.coord, self.percept_config)
        # 将位置信息添加到空间记忆
        for tile in scope:
            if tile.has_address("game_object"):
                self.spatial.add_leaf(tile.address)
                
        # 初始化事件字典和当前区域
        events, arena = {}, self.get_tile().get_address("arena")
        # 收集范围内的所有事件
        for tile in scope:
            # 跳过没有事件或在不同区域的位置
            if not tile.events or tile.get_address("arena") != arena:
                continue
            # 计算与智能体的距离
            dist = math.dist(tile.coord, self.coord)
            # 记录每个事件及其距离
            for event in tile.get_events():
                if dist < events.get(event, float("inf")):
                    events[event] = dist
                    
        # 按距离排序事件
        events = list(sorted(events.keys(), key=lambda k: events[k]))
        # 初始化概念列表和有效事件计数
        self.concepts, valid_num = [], 0
        # 处理带宽限制内的事件
        for idx, event in enumerate(events[: self.percept_config["att_bandwidth"]]):
            # 获取最近的记忆节点
            recent_nodes = (
                self.associate.retrieve_events() + self.associate.retrieve_chats()
            )
            recent_nodes = set(n.describe for n in recent_nodes)
            # 跳过已经记忆的事件
            if event.get_describe() not in recent_nodes:
                # 处理空闲事件
                if event.object == "idle" or event.object == "空闲":
                    node = Concept.from_event(
                        "idle_" + str(idx), "event", event, poignancy=1
                    )
                else:
                    # 处理有意义的事件
                    valid_num += 1
                    # 确定事件类型（对话或普通事件）
                    node_type = "chat" if event.fit(self.name, "对话") else "event"
                    # 添加事件到记忆
                    node = self._add_concept(node_type, event)
                    # 增加情感强度
                    self.status["poignancy"] += node.poignancy
                # 添加到当前概念列表
                self.concepts.append(node)
                
        # 过滤掉自己产生的事件
        self.concepts = [c for c in self.concepts if c.event.subject != self.name]
        # 记录感知结果
        self.logger.info(
            "{} percept {}/{} concepts".format(self.name, valid_num, len(self.concepts))
        )

    def make_plan(self, agents):
        """
        制定行动计划
        
        参数:
            agents: 所有智能体的字典，用于交互决策
        """
        # 尝试对周围事件做出反应
        if self._reaction(agents):
            return
        # 如果有移动路径，不需要创建新计划
        if self.path:
            return
        # 如果当前行动已完成，决定下一步行动
        if self.action.finished():
            self.action = self._determine_action()

    def make_event(self, subject, describe, address):
        """
        创建事件对象
        
        参数:
            subject: 事件主体
            describe: 事件描述
            address: 事件地址
        返回:
            创建的Event对象
        """
        # 清理描述文本中的特殊字符
        e_describe = describe.replace("(", "").replace(")", "").replace("<", "").replace(">", "")
        # 移除冗余的主体描述
        if e_describe.startswith(subject + "此时"):
            e_describe = e_describe[len(subject + "此时"):]
        if e_describe.startswith(subject):
            e_describe = e_describe[len(subject):]
        # 创建事件对象
        event = memory.Event(
            subject, "此时", e_describe, describe=describe, address=address
        )
        return event

    def reflect(self):
        """
        反思并整合记忆
        当情感强度达到阈值时，整理思考并形成新记忆
        """
        # 内部函数：添加思考记忆
        def _add_thought(thought, evidence=None):
            # 创建思考事件
            event = self.make_event(self.name, thought, self.get_tile().get_address())
            # 添加思考概念到记忆
            return self._add_concept("thought", event, filling=evidence)

        # 如果情感强度未达到阈值，不执行反思
        if self.status["poignancy"] < self.think_config["poignancy_max"]:
            return
            
        # 检索事件和思考记忆
        nodes = self.associate.retrieve_events() + self.associate.retrieve_thoughts()
        if not nodes:
            return
            
        # 记录反思开始
        self.logger.info(
            "{} reflect(P{}/{}) with {} concepts...".format(
                self.name,
                self.status["poignancy"],
                self.think_config["poignancy_max"],
                len(nodes),
            )
        )
        
        # 按最近访问时间排序并限制数量
        nodes = sorted(nodes, key=lambda n: n.access, reverse=True)[
            : self.associate.max_importance
        ]
        
        # 生成反思焦点
        focus = self.completion("reflect_focus", nodes, 3)
        # 根据焦点检索相关记忆
        retrieved = self.associate.retrieve_focus(focus, reduce_all=False)
        # 为每组检索结果生成洞察
        for r_nodes in retrieved.values():
            thoughts = self.completion("reflect_insights", r_nodes, 5)
            # 添加每个洞察到记忆
            for thought, evidence in thoughts:
                _add_thought(thought, evidence)
                
        # 总结对话记忆
        if self.chats:
            recorded, evidence = set(), []
            # 收集与其他智能体的对话记忆
            for name, _ in self.chats:
                if name == self.name or name in recorded:
                    continue
                res = self.associate.retrieve_chats(name)
                if res and len(res) > 0:
                    node = res[-1]
                    evidence.append(node.node_id)
            # 基于对话制定计划
            thought = self.completion("reflect_chat_planing", self.chats)
            _add_thought(f"对于 {self.name} 的计划：{thought}", evidence)
            # 基于对话形成记忆
            thought = self.completion("reflect_chat_memory", self.chats)
            _add_thought(f"{self.name} {thought}", evidence)
            
        # 重置情感强度和对话记录
        self.status["poignancy"] = 0
        self.chats = []

    # def find_path(self, agents):
    #     """
    #     寻找到目标位置的路径
    #
    #     参数:
    #         agents: 所有智能体的字典，用于避免冲突
    #     返回:
    #         移动路径的坐标列表
    #     """
    #     # 获取当前事件的地址
    #     address = self.get_event().address
    #     # 如果已有路径，直接返回
    #     if self.path:
    #         return self.path
    #     # 如果已在目标位置，不需要移动
    #     if address == self.get_tile().get_address():
    #         return []
    #     # 处理特殊的等待状态
    #     if address[0] == "<waiting>":
    #         return []
    #
    #     # 确定目标位置
    #     if address[0] == "<persona>":
    #         # 如果目标是另一个智能体，获取其周围的位置
    #         target_tiles = self.maze.get_around(agents[address[1]].coord)
    #     else:
    #         # 否则获取地址对应的所有位置
    #         target_tiles = self.maze.get_address_tiles(address)
    #
    #     # 如果已在目标位置之一，不需要移动
    #     if tuple(self.coord) in target_tiles:
    #         return []
    #
    #     # 内部函数：判断是否忽略目标位置
    #     def _ignore_target(t_coord):
    #         # 忽略当前位置
    #         if list(t_coord) == list(self.coord):
    #             return True
    #         # 获取位置上的事件
    #         events = self.maze.tile_at(t_coord).get_events()
    #         # 忽略已有其他智能体的位置
    #         if any(e.subject in agents for e in events):
    #             return True
    #         return False
    #
    #     # 过滤掉需要忽略的目标位置
    #     target_tiles = [t for t in target_tiles if not _ignore_target(t)]
    #     # 如果没有可用的目标位置，返回空路径
    #     if not target_tiles:
    #         return []
    #
    #     # 如果目标位置过多，随机选择部分以提高效率
    #     if len(target_tiles) >= 4:
    #         target_tiles = random.sample(target_tiles, 4)
    #
    #     # 计算到每个目标位置的路径
    #     # paths = {t: self.maze.find_path(self.coord, t) for t in target_tiles}
    #     paths = {
    #         t: self.maze.find_path(self.coord, t)
    #         for t in target_tiles
    #     }
    #     paths = {k: v for k, v in paths.items() if v}  # 移除空路径
    #     # 选择最短的路径
    #     target = min(paths, key=lambda p: len(paths[p]))
    #     # 返回路径（跳过起始位置）
    #     return paths[target][1:]
    def find_path(self, agents):
        """
        寻找到目标位置的路径

        参数:
            agents: 所有智能体的字典，用于避免冲突
        返回:
            移动路径的坐标列表
        """
        address = self.get_event().address

        if self.path:
            return self.path

        if address == self.get_tile().get_address():
            return []

        if address[0] == "<waiting>":
            return []

        if address[0] == "<persona>":
            target_tiles = self.maze.get_around(agents[address[1]].coord)
        else:
            target_tiles = self.maze.get_address_tiles(address)

        if tuple(self.coord) in target_tiles:
            return []

        def _ignore_target(t_coord):
            if list(t_coord) == list(self.coord):
                return True
            events = self.maze.tile_at(t_coord).get_events()
            if any(e.subject in agents for e in events):
                return True
            return False

        target_tiles = [t for t in target_tiles if not _ignore_target(t)]

        if not target_tiles:
            return []

        if len(target_tiles) >= 4:
            target_tiles = random.sample(target_tiles, 4)

        paths = {
            t: self.maze.find_path(self.coord, t)
            for t in target_tiles
        }
        paths = {k: v for k, v in paths.items() if v}

        if not paths:
            self.logger.warning(f"[{self.name}] 没有可达目标路径，跳过移动。")
            return []

        target = min(paths, key=lambda p: len(paths[p]))
        return paths[target][1:]  # 跳过起点

    def _determine_action(self):
        """
        决定下一步行动
        
        基于当前计划和空间记忆，确定智能体应该执行的具体行动
        返回:
            创建的Action对象
        """
        self.logger.info("{} is determining action...".format(self.name))
        # 获取当前计划和详细计划
        plan, de_plan = self.schedule.current_plan()
        # 准备描述列表，包含主计划和细节计划
        describes = [plan["describe"], de_plan["describe"]]
        # 尝试查找计划对应的位置地址
        address = self.spatial.find_address(describes[0], as_list=True)
        
        # 如果找不到位置，需要确定新位置
        if not address:
            # 获取当前位置
            tile = self.get_tile()
            # 准备用于确定位置的参数
            kwargs = {
                "describes": describes,
                "spatial": self.spatial,
                "address": tile.get_address("world", as_list=True),
            }
            # 确定区域
            kwargs["address"].append(
                self.completion("determine_sector", **kwargs, tile=tile)
            )
            # 确定具体场所
            arenas = self.spatial.get_leaves(kwargs["address"])
            if len(arenas) == 1:
                kwargs["address"].append(arenas[0])
            else:
                kwargs["address"].append(self.completion("determine_arena", **kwargs))
            # 确定具体对象
            objs = self.spatial.get_leaves(kwargs["address"])
            if len(objs) == 1:
                kwargs["address"].append(objs[0])
            elif len(objs) > 1:
                kwargs["address"].append(self.completion("determine_object", **kwargs))
            address = kwargs["address"]

        # 创建智能体事件
        event = self.make_event(self.name, describes[-1], address)
        # 创建对象事件
        obj_describe = self.completion("describe_object", address[-1], describes[-1])
        obj_event = self.make_event(address[-1], obj_describe, address)

        # 设置事件表情符号
        event.emoji = f"{de_plan['describe']}"

        # 创建并返回行动对象
        return memory.Action(
            event,
            obj_event,
            duration=de_plan["duration"],
            start=utils.get_timer().daily_time(de_plan["start"]),
        )

    def _reaction(self, agents=None, ignore_words=None):
        """
        对周围事件做出反应
        
        参数:
            agents: 所有智能体的字典，用于交互决策
            ignore_words: 要忽略的关键词列表
        返回:
            是否产生了反应
        """
        focus = None
        ignore_words = ignore_words or ["空闲"]

        # 内部函数：判断概念是否与其他智能体相关
        def _focus(concept):
            return concept.event.subject in agents

        # 内部函数：判断概念是否包含忽略词
        def _ignore(concept):
            return any(i in concept.describe for i in ignore_words)

        # 优先考虑与其他智能体相关的概念
        if agents:
            priority = [i for i in self.concepts if _focus(i)]
            if priority:
                focus = random.choice(priority)
                
        # 如果没有找到优先概念，考虑其他有意义的概念
        if not focus:
            priority = [i for i in self.concepts if not _ignore(i)]
            if priority:
                focus = random.choice(priority)
                
        # 如果没有找到焦点或焦点不是智能体，不做反应
        if not focus or focus.event.subject not in agents:
            return
            
        # 获取相关智能体和关系信息
        other, focus = agents[focus.event.subject], self.associate.get_relation(focus)

        # 尝试与其他智能体交谈
        if self._chat_with(other, focus):
            return True
        # 尝试等待其他智能体
        if self._wait_other(other, focus):
            return True
        return False

    def _skip_react(self, other):
        """
        判断是否应该跳过对其他智能体的反应
        
        参数:
            other: 其他智能体实例
        返回:
            是否应该跳过反应
        """
        # 内部函数：判断事件是否应该跳过
        def _skip(event):
            # 跳过没有地址或睡觉状态的事件
            if not event.address or "sleeping" in event.get_describe(False) or "睡觉" in event.get_describe(False):
                return True
            # 跳过未开始的事件
            if event.predicate == "待开始":
                return True
            return False

        # 晚上11点后不做反应
        if utils.get_timer().daily_duration(mode="hour") >= 23:
            return True
        # 如果自己或对方的事件应该跳过，不做反应
        if _skip(self.get_event()) or _skip(other.get_event()):
            return True
        return False

    def _chat_with(self, other, focus):
        """
        与其他智能体进行对话
        
        参数:
            other: 其他智能体实例
            focus: 对话焦点概念
        返回:
            是否成功开始对话
        """
        # 如果任一方未完成日程初始化，不开始对话
        if len(self.schedule.daily_schedule) < 1 or len(other.schedule.daily_schedule) < 1:
            # initializing
            return False
            
        # 检查是否应该跳过反应
        if self._skip_react(other):
            return False
            
        # 如果对方正在移动，不开始对话
        if other.path:
            return False
            
        # 如果任一方已经在对话中，不开始新对话
        if self.get_event().fit(predicate="对话") or other.get_event().fit(predicate="对话"):
            return False

        # 检索与对方的历史对话
        chats = self.associate.retrieve_chats(other.name)
        if chats:
            # 计算上次对话的时间差
            delta = utils.get_timer().get_delta(chats[0].create)
            self.logger.info(
                "retrieved chat between {} and {}({} min):\n{}".format(
                    self.name, other.name, delta, chats[0]
                )
            )
            # 如果上次对话在一小时内，不开始新对话
            if delta < 60:
                return False

        # 决定是否要开始对话
        if not self.completion("decide_chat", self, other, focus, chats):
            return False

        # 记录对话决定
        self.logger.info("{} decides chat with {}".format(self.name, other.name))
        # 初始化对话状态
        start, chats = utils.get_timer().get_date(), []
        # 获取双方关系概述
        relations = [
            self.completion("summarize_relation", self, other.name),
            other.completion("summarize_relation", other, self.name),
        ]

        #使用角色字段检查这是否是医疗咨询
        is_medical_consultation = (
            (self.role == "doctor" and other.role == "patient") or
            (self.role == "patient" and other.role == "doctor")
        )

        if is_medical_consultation:
            doctor = self if self.role == "doctor" else other
            patient = other if self.role == "doctor" else self
            self.logger.info(f"医患对话: {doctor.name}(医生) 和 {patient.name}(患者)")


        # 开始对话循环
        for i in range(self.chat_iter):
            if is_medical_consultation:
                #处理医疗咨询聊天
                if i == 0:
                    #医生询问症状
                    text = "请详细描述一下你的症状。"
                    chats.append((self.name, text))
                    
                    #患者描述症状
                    symptoms = other.completion(
                        "describe_symptoms", other, self
                    )
                    chats.append((other.name, symptoms))
                    
                    #获取诊断支持
                    diagnostic_info = self.get_medical_diagnosis(symptoms)
                    
                    #医生根据RAG结果提供诊断
                    diagnosis = self.completion(
                        "provide_diagnosis", self, symptoms, diagnostic_info
                    )
                    chats.append((self.name, diagnosis))
                    break
            else:
                # Normal chat
                # 生成自己的对话内容
                text = self.completion(
                    "generate_chat", self, other, relations[0], chats
                )

                if i > 0:
                    # 对于发起对话的Agent，从第2轮对话开始，检查是否出现"复读"现象
                    end = self.completion(
                        "generate_chat_check_repeat", self, chats, text
                    )
                    if end:
                        break

                    # 对于发起对话的Agent，从第2轮对话开始，检查话题是否结束
                    chats.append((self.name, text))
                    end = self.completion(
                        "decide_chat_terminate", self, other, chats
                    )
                    if end:
                        break
                else :
                    chats.append((self.name, text))

                # 生成对方的对话内容
                text = other.completion(
                    "generate_chat", other, self, relations[1], chats
                )
                if i > 0:
                    # 对于响应对话的Agent，从第2轮开始，检查是否出现"复读"现象
                    end = self.completion(
                        "generate_chat_check_repeat", other, chats, text
                    )
                    if end:
                        break

                chats.append((other.name, text))

                # 对于响应对话的Agent，从第1轮开始，检查话题是否结束
                end = other.completion(
                    "decide_chat_terminate", other, self, chats
                )
                if end:
                    break

        # 记录对话到全局对话历史
        key = utils.get_timer().get_date("%Y%m%d-%H:%M")
        if key not in self.conversation.keys():
            self.conversation[key] = []
        self.conversation[key].append({f"{self.name} -> {other.name} @ {'，'.join(self.get_event().address)}": chats})

        # 记录对话内容
        self.logger.info(
            "{} and {} has chats\n  {}".format(
                self.name,
                other.name,
                "\n  ".join(["{}: {}".format(n, c) for n, c in chats]),
            )
        )
        
        # 总结对话内容
        chat_summary = self.completion("summarize_chats", chats)
        # 计算对话持续时间（基于对话长度）
        duration = int(sum([len(c[1]) for c in chats]) / 240)
        
        # 更新双方的日程安排
        self.schedule_chat(
            chats, chat_summary, start, duration, other
        )
        other.schedule_chat(chats, chat_summary, start, duration, self)
        self.re_make_schedule(chat=chats)
        other.re_make_schedule(chat=chats)
        return True

    def _wait_other(self, other, focus):
        """
        等待另一个智能体完成活动
        
        参数:
            other: 其他智能体实例
            focus: 等待焦点概念
        返回:
            是否决定等待
        """
        # 检查是否应该跳过反应
        if self._skip_react(other):
            return False
            
        # 如果没有移动路径，不需要等待
        if not self.path:
            return False
            
        # 如果不在对方所在位置，不等待
        if self.get_event().address != other.get_tile().get_address():
            return False
            
        # 决定是否等待
        if not self.completion("decide_wait", self, other, focus):
            return False
            
        # 记录等待决定
        self.logger.info("{} decides wait to {}".format(self.name, other.name))
        # 获取当前时间
        start = utils.get_timer().get_date()
        # 计算等待时间（对方行动结束时间 - 当前时间）
        t = other.action.end - start
        duration = int(t.total_seconds() / 60)
        
        # 创建等待事件
        event = memory.Event(
            self.name,
            "waiting to start",
            self.get_event().get_describe(False),
            # address=["<waiting>"] + self.get_event().address,
            address=self.get_event().address,
            emoji=f"⌛",
        )
        # 修改日程安排
        self.revise_schedule(event, start, duration)

    def schedule_chat(self, chats, chats_summary, start, duration, other, address=None):
        """
        安排对话活动到日程表
        
        参数:
            chats: 对话内容列表
            chats_summary: 对话摘要
            start: 开始时间
            duration: 持续时间
            other: 对话对象
            address: 位置地址（可选）
        """
        # 添加对话到历史记录
        self.chats.extend(chats)
        # 创建对话事件
        event = memory.Event(
            self.name,
            "对话",
            other.name,
            describe=chats_summary,
            address=address or self.get_tile().get_address(),
            emoji=f"💬",
        )
        # 修改日程安排
        self.revise_schedule(event, start, duration)

    def _add_concept(
        self,
        e_type,
        event,
        create=None,
        expire=None,
        filling=None,
    ):
        """
        添加概念到记忆
        
        参数:
            e_type: 概念类型（事件、思考、对话等）
            event: 事件对象
            create: 创建时间（可选）
            expire: 过期时间（可选）
            filling: 相关概念ID（可选）
        返回:
            创建的Concept对象
        """
        # 根据事件类型确定情感强度
        if event.fit(None, "is", "idle"):
            poignancy = 1
        elif event.fit(None, "此时", "空闲"):
            poignancy = 1
        elif e_type == "chat":
            # 对话事件的情感强度
            poignancy = self.completion("poignancy_chat", event)
        else:
            # 其他事件的情感强度
            poignancy = self.completion("poignancy_event", event)
            
        # 记录添加概念
        self.logger.debug("{} add associate {}".format(self.name, event))
        
        # 添加到联想记忆并返回
        return self.associate.add_node(
            e_type,
            event,
            poignancy,
            create=create,
            expire=expire,
            filling=filling,
        )

    def get_tile(self):
        """
        获取智能体当前所在的位置格子
        
        返回:
            Tile对象
        """
        return self.maze.tile_at(self.coord)

    def get_event(self, as_act=True):
        """
        获取智能体当前的事件
        
        参数:
            as_act: 是否获取行动事件（True）或对象事件（False）
        返回:
            Event对象
        """
        return self.action.event if as_act else self.action.obj_event

    def is_awake(self):
        """
        判断智能体是否处于清醒状态
        
        返回:
            布尔值，表示是否清醒
        """
        if not self.action:
            return True
        # 检查是否在睡觉（英文或中文描述）
        if self.get_event().fit(self.name, "is", "sleeping"):
            return False
        if self.get_event().fit(self.name, "正在", "睡觉"):
            return False
        return True

    def llm_available(self):
        """
        判断大语言模型是否可用
        
        返回:
            布尔值，表示LLM是否可用
        """
        if not self._llm:
            return False
        return self._llm.is_available()

    def to_dict(self, with_action=True):
        """
        将智能体状态转换为字典格式
        
        参数:
            with_action: 是否包含行动信息
        返回:
            表示智能体状态的字典
        """
        # 准备基本信息
        info = {
            "status": self.status,
            "schedule": self.schedule.to_dict(),
            "associate": self.associate.to_dict(),
            "chats": self.chats,
            "currently": self.scratch.currently,
        }
        # 如果需要，添加行动信息
        if with_action:
            info.update({"action": self.action.to_dict()})
        return info
    
    def get_medical_diagnosis(self, symptoms):
        """使用RAG根据症状进行医学诊断。"""
        if not self.medical_rag:
            return None
            
        diagnostic_support = self.medical_rag.get_diagnostic_support(symptoms)
        return diagnostic_support
