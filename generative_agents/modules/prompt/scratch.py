"""generative_agents.prompt.scratch
提供各种提示生成和处理功能，用于与大语言模型交互
"""

import random
import datetime
import re
from string import Template

from modules import utils
from modules.memory import Event
from modules.model import parse_llm_output


class Scratch:
    """
    Scratch类用于生成和处理各种提示语
    
    负责构建与大语言模型交互的提示语，并处理返回的响应
    
    属性:
        name: 智能体名称
        currently: 智能体当前状态描述
        config: 智能体配置信息字典
        template_path: 提示模板文件路径
    """
    def __init__(self, name, currently, config):
        """
        初始化Scratch对象
        
        参数:
            name: 智能体名称
            currently: 智能体当前状态描述
            config: 智能体配置信息字典
        """
        self.name = name
        self.currently = currently
        self.config = config
        self.template_path = "data/prompts"

    def build_prompt(self, template, data):
        """
        构建提示语
        
        从模板文件读取内容并填充数据，生成完整的提示语
        
        参数:
            template: 模板文件名（不含扩展名）
            data: 要填充到模板中的数据字典
        返回:
            填充数据后的完整提示语
        """
        # 从指定路径读取模板文件
        with open(f"{self.template_path}/{template}.txt", "r", encoding="utf-8") as file:
            file_content = file.read()

        # 创建模板对象并填充数据
        template = Template(file_content)
        filled_content = template.substitute(data)

        return filled_content

    def _base_desc(self):
        """
        生成智能体的基础描述
        
        使用基础描述模板，填充智能体的名称、特性和当前状态等信息
        
        返回:
            智能体的基础描述文本
        """
        # 构建基础描述提示语
        return self.build_prompt(
            "base_desc",
            {
                "name": self.name,  # 智能体名称
                "age": self.config["age"],  # 智能体年龄
                "innate": self.config["innate"],  # 先天特性
                "learned": self.config["learned"],  # 后天特性
                "lifestyle": self.config["lifestyle"],  # 生活方式
                "daily_plan": self.config["daily_plan"],  # 日常计划
                "date": utils.get_timer().daily_format_cn(),  # 当前日期（中文格式）
                "currently": self.currently,  # 当前状态描述
            }
        )

    def prompt_poignancy_event(self, event):
        """
        生成事件情感强度评估的提示语
        
        让大语言模型评估事件对智能体的情感影响程度
        
        参数:
            event: 要评估的事件对象
        返回:
            包含提示语、解析回调函数和默认情感强度的字典
        """
        # 构建事件情感强度评估提示语
        prompt = self.build_prompt(
            "poignancy_event",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "agent": self.name,  # 智能体名称
                "event": event.get_describe(),  # 事件描述
            }
        )

        # 定义回调函数，从模型响应中提取情感强度评分
        def _callback(response):
            # 匹配情感强度评分的正则表达式模式
            pattern = [
                "评分[:： ]+(\d{1,2})",  # 匹配"评分: 数字"格式
                "(\d{1,2})",  # 匹配任意数字
            ]
            # 解析响应，提取情感强度评分（匹配最后一个结果）
            return int(parse_llm_output(response, pattern, "match_last"))

        # 返回完整的提示语配置，默认情感强度为1-10的随机整数
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": random.choice(list(range(10))) + 1,
        }

    def prompt_poignancy_chat(self, event):
        """
        生成对话情感强度评估的提示语
        
        让大语言模型评估对话事件对智能体的情感影响程度
        
        参数:
            event: 要评估的对话事件对象
        返回:
            包含提示语、解析回调函数和默认情感强度的字典
        """
        # 构建对话情感强度评估提示语
        prompt = self.build_prompt(
            "poignancy_chat",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "agent": self.name,  # 智能体名称
                "event": event.get_describe(),  # 对话事件描述
            }
        )

        # 定义回调函数，从模型响应中提取情感强度评分
        def _callback(response):
            # 匹配情感强度评分的正则表达式模式
            pattern = [
                "评分[:： ]+(\d{1,2})",  # 匹配"评分: 数字"格式
                "(\d{1,2})",  # 匹配任意数字
            ]
            # 解析响应，提取情感强度评分（匹配最后一个结果）
            return int(parse_llm_output(response, pattern, "match_last"))

        # 返回完整的提示语配置，默认情感强度为1-10的随机整数
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": random.choice(list(range(10))) + 1,
        }

    def prompt_wake_up(self):
        """
        生成决定起床时间的提示语
        
        让大语言模型根据智能体的特性和生活方式决定其起床时间
        
        返回:
            包含提示语、解析回调函数和默认起床时间的字典
        """
        # 构建决定起床时间的提示语
        prompt = self.build_prompt(
            "wake_up",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "lifestyle": self.config["lifestyle"],  # 生活方式
                "agent": self.name,  # 智能体名称
            }
        )

        # 定义回调函数，从模型响应中提取起床时间
        def _callback(response):
            # 匹配起床时间的正则表达式模式
            patterns = [
                "(\d{1,2}):00",  # 匹配"数字:00"格式
                "(\d{1,2})",     # 匹配任意数字
                "\d{1,2}",       # 匹配任意数字（备用）
            ]
            # 解析响应，提取起床时间
            wake_up_time = int(parse_llm_output(response, patterns))
            # 确保起床时间不超过11点
            if wake_up_time > 11:
                wake_up_time = 11
            return wake_up_time

        # 返回完整的提示语配置，默认起床时间为6点
        return {"prompt": prompt, "callback": _callback, "failsafe": 6}

    def prompt_schedule_init(self, wake_up):
        """
        生成初始日程计划的提示语
        
        让大语言模型根据智能体的特性和起床时间制定一个初步的日程计划
        
        参数:
            wake_up: 起床时间（小时）
        返回:
            包含提示语、解析回调函数和默认日程计划的字典
        """
        # 构建初始日程计划提示语
        prompt = self.build_prompt(
            "schedule_init",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "lifestyle": self.config["lifestyle"],  # 生活方式
                "agent": self.name,  # 智能体名称
                "wake_up": wake_up,  # 起床时间
            }
        )

        # 定义回调函数，从模型响应中提取日程计划列表
        def _callback(response):
            # 匹配日程计划的正则表达式模式
            patterns = [
                "\d{1,2}\. (.*)。",  # 匹配"数字. 内容。"格式
                "\d{1,2}\. (.*)",    # 匹配"数字. 内容"格式
                "\d{1,2}\) (.*)。",  # 匹配"数字) 内容。"格式
                "\d{1,2}\) (.*)",    # 匹配"数字) 内容"格式
                "(.*)。",            # 匹配"内容。"格式
                "(.*)",              # 匹配任何内容
            ]
            # 解析响应，提取所有日程计划
            return parse_llm_output(response, patterns, mode="match_all")

        # 设置默认日程计划
        failsafe = [
            "早上6点起床并完成早餐的例行工作",
            "早上7点吃早餐",
            "早上8点看书",
            "中午12点吃午饭",
            "下午1点小睡一会儿",
            "晚上7点放松一下，看电视",
            "晚上11点睡觉",
        ]
        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_schedule_daily(self, wake_up, daily_schedule):
        """
        生成详细每小时日程的提示语
        
        让大语言模型根据初始日程计划制定详细的每小时活动安排
        
        参数:
            wake_up: 起床时间（小时）
            daily_schedule: 初始日程计划列表
        返回:
            包含提示语、解析回调函数和默认每小时日程的字典
        """
        # 初始化每小时日程文本，先填充睡眠时间
        hourly_schedule = ""
        for i in range(wake_up):
            hourly_schedule += f"[{i}:00] 睡觉\n"
        # 剩余时间留空待填充
        for i in range(wake_up, 24):
            hourly_schedule += f"[{i}:00] <活动>\n"

        # 构建详细每小时日程提示语
        prompt = self.build_prompt(
            "schedule_daily",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "agent": self.name,  # 智能体名称
                "daily_schedule": "；".join(daily_schedule),  # 初始日程计划
                "hourly_schedule": hourly_schedule,  # 每小时日程框架
            }
        )

        # 设置默认每小时日程
        failsafe = {
            "6:00": "起床并完成早晨的例行工作",
            "7:00": "吃早餐",
            "8:00": "读书",
            "9:00": "读书",
            "10:00": "读书",
            "11:00": "读书",
            "12:00": "吃午饭",
            "13:00": "小睡一会儿",
            "14:00": "小睡一会儿",
            "15:00": "小睡一会儿",
            "16:00": "继续工作",
            "17:00": "继续工作",
            "18:00": "回家",
            "19:00": "放松，看电视",
            "20:00": "放松，看电视",
            "21:00": "睡前看书",
            "22:00": "准备睡觉",
            "23:00": "睡觉",
        }

        # 定义回调函数，从模型响应中提取每小时日程
        def _callback(response):
            # 匹配每小时日程的正则表达式模式
            patterns = [
                "\[(\d{1,2}:\d{2})\] " + self.name + "(.*)。",  # 匹配"[时间] 名字活动。"格式
                "\[(\d{1,2}:\d{2})\] " + self.name + "(.*)",    # 匹配"[时间] 名字活动"格式
                "\[(\d{1,2}:\d{2})\] " + "(.*)。",              # 匹配"[时间] 活动。"格式
                "\[(\d{1,2}:\d{2})\] " + "(.*)",                # 匹配"[时间] 活动"格式
            ]
            # 解析响应，提取所有每小时日程
            outputs = parse_llm_output(response, patterns, mode="match_all")
            # 确保至少有5个日程项目
            assert len(outputs) >= 5, "less than 5 schedules"
            # 转换为时间-活动的字典格式
            return {s[0]: s[1] for s in outputs}

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_schedule_decompose(self, plan, schedule):
        """
        生成将计划分解为小步骤的提示语
        
        让大语言模型将较长时间的计划分解成更小的步骤
        
        参数:
            plan: 要分解的计划对象
            schedule: 日程对象，包含计划的上下文
        返回:
            包含提示语、解析回调函数和默认分解步骤的字典
        """
        # 定义辅助函数，用于格式化计划描述
        def _plan_des(plan):
            start, end = schedule.plan_stamps(plan, time_format="%H:%M")
            return f'{start} 至 {end}，{self.name} 计划 {plan["describe"]}'

        # 获取当前计划的前后计划索引
        indices = range(
            max(plan["idx"] - 1, 0), min(plan["idx"] + 2, len(schedule.daily_schedule))
        )

        # 获取当前计划的开始和结束时间
        start, end = schedule.plan_stamps(plan, time_format="%H:%M")
        # 计算时间增量，至少为5分钟
        increment = max(int(plan["duration"] / 100) * 5, 5)

        # 构建计划分解提示语
        prompt = self.build_prompt(
            "schedule_decompose",
            {
                "base_desc": self._base_desc(),  # 智能体基础描述
                "agent": self.name,  # 智能体名称
                "plan": "；".join([_plan_des(schedule.daily_schedule[i]) for i in indices]),  # 计划上下文
                "increment": increment,  # 时间增量
                "start": start,  # 开始时间
                "end": end,  # 结束时间
            }
        )

        # 定义回调函数，从模型响应中提取分解步骤
        def _callback(response):
            # 匹配分解步骤的正则表达式模式
            patterns = [
                "\d{1,2}\) .*\*计划\* (.*)[\(（]+耗时[:： ]+(\d{1,2})[,， ]+剩余[:： ]+\d*[\)）]",  # 匹配"数字) *计划* 内容(耗时: 数字, 剩余: 数字)"格式
            ]
            # 解析响应，提取所有分解步骤
            schedules = parse_llm_output(response, patterns, mode="match_all")
            # 转换为步骤描述和耗时的元组列表
            schedules = [(s[0].strip("."), int(s[1])) for s in schedules]
            # 计算剩余时间，如有剩余则添加一个原计划作为最后一个步骤
            left = plan["duration"] - sum([s[1] for s in schedules])
            if left > 0:
                schedules.append((plan["describe"], left))
            return schedules

        # 设置默认分解步骤，简单地将计划按10分钟平均分解
        failsafe = [(plan["describe"], 10) for _ in range(int(plan["duration"] / 10))]
        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_schedule_revise(self, action, schedule):
        """
        生成修改计划的提示语
        
        让大语言模型根据新发生的事件修改已有的计划
        
        参数:
            action: 新发生的事件动作
            schedule: 日程对象，包含原有计划
        返回:
            包含提示语、解析回调函数和默认修改计划的字典
        """
        # 获取当前计划及其上下文
        plan, _ = schedule.current_plan()
        # 获取当前计划的开始和结束时间
        start, end = schedule.plan_stamps(plan, time_format="%H:%M")
        # 获取新事件开始的分钟数
        act_start_minutes = utils.daily_duration(action.start)
        # 初始化原计划和新计划列表
        original_plan, new_plan = [], []

        # 定义辅助函数，用于格式化计划描述
        def _plan_des(start, end, describe):
            if not isinstance(start, str):
                start = start.strftime("%H:%M")
            if not isinstance(end, str):
                end = end.strftime("%H:%M")
            return "[{} 至 {}] {}".format(start, end, describe)

        # 构建原计划和新计划的描述
        for de_plan in plan["decompose"]:
            # 获取分解步骤的开始和结束时间
            de_start, de_end = schedule.plan_stamps(de_plan, time_format="%H:%M")
            # 添加到原计划列表
            original_plan.append(_plan_des(de_start, de_end, de_plan["describe"]))
            
            # 根据事件开始时间决定如何调整计划
            if de_plan["start"] + de_plan["duration"] <= act_start_minutes:
                # 如果分解步骤在事件开始前已结束，保持不变
                new_plan.append(_plan_des(de_start, de_end, de_plan["describe"]))
            elif de_plan["start"] <= act_start_minutes:
                # 如果分解步骤与事件有重叠，分成两部分
                new_plan.extend(
                    [
                        _plan_des(de_start, action.start, de_plan["describe"]),  # 事件前部分
                        _plan_des(
                            action.start, action.end, action.event.get_describe(False)  # 事件本身
                        ),
                    ]
                )

        # 将列表转换为字符串格式
        original_plan, new_plan = "\n".join(original_plan), "\n".join(new_plan)

        # 构建修改计划的提示语
        prompt = self.build_prompt(
            "schedule_revise",
            {
                "agent": self.name,  # 智能体名称
                "start": start,  # 原计划开始时间
                "end": end,  # 原计划结束时间
                "original_plan": original_plan,  # 原计划描述
                "duration": action.duration,  # 新事件持续时间
                "event": action.event.get_describe(),  # 新事件描述
                "new_plan": new_plan,  # 新计划初步描述
            }
        )

        # 定义回调函数，从模型响应中提取修改后的计划
        def _callback(response):
            # 匹配计划时间段的正则表达式模式
            patterns = [
                "^\[(\d{1,2}:\d{1,2}) ?- ?(\d{1,2}:\d{1,2})\] (.*)",  # 匹配"[时间 - 时间] 描述"格式
                "^\[(\d{1,2}:\d{1,2}) ?~ ?(\d{1,2}:\d{1,2})\] (.*)",  # 匹配"[时间 ~ 时间] 描述"格式
                "^\[(\d{1,2}:\d{1,2}) ?至 ?(\d{1,2}:\d{1,2})\] (.*)",  # 匹配"[时间 至 时间] 描述"格式
            ]
            # 解析响应，提取所有计划时间段
            schedules = parse_llm_output(response, patterns, mode="match_all")
            # 转换为分解计划对象列表
            decompose = []
            for start, end, describe in schedules:
                # 计算开始和结束的分钟数
                m_start = utils.daily_duration(utils.to_date(start, "%H:%M"))
                m_end = utils.daily_duration(utils.to_date(end, "%H:%M"))
                # 添加到分解计划列表
                decompose.append(
                    {
                        "idx": len(decompose),  # 索引
                        "describe": describe,  # 描述
                        "start": m_start,  # 开始分钟数
                        "duration": m_end - m_start,  # 持续时间
                    }
                )
            return decompose

        # 返回完整的提示语配置，默认使用原计划的分解步骤
        return {"prompt": prompt, "callback": _callback, "failsafe": plan["decompose"]}

    
    # """格式化聊天或日程数据，使其更易读"""
    def format_chat_schedule(self,schedule_data):
    
        formatted_lines = []

        for time_slot, activity in schedule_data.items():
            # 处理普通时间槽
            if isinstance(activity, str):
                formatted_lines.append(f"\n  {time_slot}: {activity}")
            
            # 处理嵌套的时间槽（如09:00~10:00中的细分）
            elif isinstance(activity, dict):
                # 主时间槽标题
                main_title = time_slot.split(':')[0]  # 提取主要时间范围
                formatted_lines.append(f"\n  {main_title}:")
                
                # 嵌套的详细时间槽
                for sub_time, sub_activity in activity.items():
                    formatted_lines.append(f"    - {sub_time}: {sub_activity}")

        return "\n".join(formatted_lines)

    
    #重新计划对话后的日程
    def prompt_plan_revise(self,chats,schedules):
        # 获取当前计划及其上下文
        plan, _ = schedules.current_plan()
        # 获取当前计划的开始和结束时间
        start, end = schedules.plan_stamps(plan, time_format="%H:%M")
        from modules.game import get_game
        game = get_game()
        agent = game.get_agent(self.name)
        prompt = self.build_prompt(
            "plan_revise",
            {
                "base_desc":self._base_desc(),#基本描述。
                "agent": self.name,  # 智能体名称
                "init_plan": self.format_chat_schedule(agent.schedule.abstract()),  # 原计划
                "end": end,  # 结束时间
                #"agent2": name, #和对话的agent
                "chats": "\n  ".join(["{}: {}".format(n, c) for n, c in chats]) # 聊天记录
            }
        )

        def _callback(response):
            # 匹配每小时日程的正则表达式模式
            patterns = [
                "\[(\d{1,2}:\d{2})\] " + self.name + "(.*)。",  # 匹配"[时间] 名字活动。"格式
                "\[(\d{1,2}:\d{2})\] " + self.name + "(.*)",  # 匹配"[时间] 名字活动"格式
                "\[(\d{1,2}:\d{2})\] " + "(.*)。",  # 匹配"[时间] 活动。"格式
                "\[(\d{1,2}:\d{2})\] " + "(.*)",  # 匹配"[时间] 活动"格式
            ]
            # 解析响应，提取所有每小时日程
            outputs = parse_llm_output(response, patterns, mode="match_all")
            # 确保至少有5个日程项目
            #assert len(outputs) >= 5, "less than 5 schedules"
            # 转换为时间-活动的字典格式
            return {s[0]: s[1] for s in outputs}

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback}

    
    def prompt_determine_sector(self, describes, spatial, address, tile):
        """
        生成决定去往哪个区域的提示语
        
        让大语言模型根据智能体的计划决定应该前往哪个区域
        
        参数:
            describes: 计划描述的列表，通常包含完整计划和分解计划
            spatial: 空间信息对象，包含区域和场所的层次结构
            address: 当前地址列表
            tile: 当前位置的瓦片对象
        返回:
            包含提示语、解析回调函数和默认区域的字典
        """
        # 获取智能体所居住区域的地址
        live_address = spatial.find_address("living_area", as_list=True)[:-1]
        # 获取当前位置的区域地址
        curr_address = tile.get_address("sector", as_list=True)

        # 构建决定区域的提示语
        prompt = self.build_prompt(
            "determine_sector",
            {
                "agent": self.name,  # 智能体名称
                "live_sector": live_address[-1],  # 居住区域
                "live_arenas": ", ".join(i for i in spatial.get_leaves(live_address)),  # 居住区域内的场所
                "current_sector": curr_address[-1],  # 当前区域
                "current_arenas": ", ".join(i for i in spatial.get_leaves(curr_address)),  # 当前区域内的场所
                "daily_plan": self.config["daily_plan"],  # 日常计划
                "areas": ", ".join(i for i in spatial.get_leaves(address)),  # 可选的区域
                "complete_plan": describes[0],  # 完整计划
                "decomposed_plan": describes[1],  # 分解计划
            }
        )

        # 获取可选区域列表
        sectors = spatial.get_leaves(address)
        # 建立场所到区域的映射关系
        arenas = {}
        for sec in sectors:
            arenas.update(
                {a: sec for a in spatial.get_leaves(address + [sec]) if a not in arenas}
            )
        # 设置默认区域（随机选择）
        failsafe = random.choice(sectors)

        # 定义回调函数，从模型响应中提取区域决策
        def _callback(response):
            # 匹配区域决策的正则表达式模式
            patterns = [
                ".*应该去[:： ]*(.*)。",  # 匹配"应该去: 内容。"格式
                ".*应该去[:： ]*(.*)",  # 匹配"应该去: 内容"格式
                "(.+)。",  # 匹配任何内容后跟句号
                "(.+)",  # 匹配任何内容
            ]
            # 解析响应，提取区域决策
            sector = parse_llm_output(response, patterns)
            # 如果提取的区域在可选区域中，直接返回
            if sector in sectors:
                return sector
            # 如果提取的是场所名称，返回对应的区域
            if sector in arenas:
                return arenas[sector]
            # 如果提取的名称以某个区域名开头，返回该区域
            for s in sectors:
                if sector.startswith(s):
                    return s
            # 如果无法匹配，返回默认区域
            return failsafe

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_determine_arena(self, describes, spatial, address):
        """
        生成决定去往哪个场所的提示语
        
        让大语言模型根据智能体的计划决定应该前往哪个具体场所
        
        参数:
            describes: 计划描述的列表，通常包含完整计划和分解计划
            spatial: 空间信息对象，包含区域和场所的层次结构
            address: 当前地址列表（包含目标区域）
        返回:
            包含提示语、解析回调函数和默认场所的字典
        """
        # 构建决定场所的提示语
        prompt = self.build_prompt(
            "determine_arena",
            {
                "agent": self.name,  # 智能体名称
                "target_sector": address[-1],  # 目标区域
                "target_arenas": ", ".join(i for i in spatial.get_leaves(address)),  # 目标区域内的场所
                "daily_plan": self.config["daily_plan"],  # 日常计划
                "complete_plan": describes[0],  # 完整计划
                "decomposed_plan": describes[1],  # 分解计划
            }
        )

        # 获取可选场所列表
        arenas = spatial.get_leaves(address)
        # 设置默认场所（随机选择）
        failsafe = random.choice(arenas)

        # 定义回调函数，从模型响应中提取场所决策
        def _callback(response):
            # 匹配场所决策的正则表达式模式
            patterns = [
                ".*应该去[:： ]*(.*)。",  # 匹配"应该去: 内容。"格式
                ".*应该去[:： ]*(.*)",  # 匹配"应该去: 内容"格式
                "(.+)。",  # 匹配任何内容后跟句号
                "(.+)",  # 匹配任何内容
            ]
            # 解析响应，提取场所决策
            arena = parse_llm_output(response, patterns)
            # 如果提取的场所在可选场所中返回，否则返回默认场所
            return arena if arena in arenas else failsafe

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_determine_object(self, describes, spatial, address):
        """
        生成决定与哪个物体交互的提示语
        
        让大语言模型根据智能体的计划决定应该与哪个物体进行交互
        
        参数:
            describes: 计划描述的列表，通常包含活动描述
            spatial: 空间信息对象，包含区域和场所的层次结构
            address: 当前地址列表（包含目标场所）
        返回:
            包含提示语、解析回调函数和默认物体的字典
        """
        # 获取可选物体列表
        objects = spatial.get_leaves(address)

        # 构建决定物体的提示语
        prompt = self.build_prompt(
            "determine_object",
            {
                "activity": describes[1],  # 活动描述
                "objects": ", ".join(objects),  # 可选物体列表
            }
        )

        # 设置默认物体（随机选择）
        failsafe = random.choice(objects)

        # 定义回调函数，从模型响应中提取物体决策
        def _callback(response):
            # 匹配物体决策的正则表达式模式
            patterns = [
                ".*是[:： ]*(.*)。",  # 匹配"是: 内容。"格式
                ".*是[:： ]*(.*)",  # 匹配"是: 内容"格式
                "(.+)。",  # 匹配任何内容后跟句号
                "(.+)",  # 匹配任何内容
            ]
            # 解析响应，提取物体决策
            obj = parse_llm_output(response, patterns)
            # 如果提取的物体在可选物体中返回，否则返回默认物体
            return obj if obj in objects else failsafe

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_describe_emoji(self, describe):
        """
        生成描述活动的表情符号的提示语
        
        让大语言模型为智能体的活动选择合适的表情符号
        
        参数:
            describe: 活动描述
        返回:
            包含提示语、解析回调函数和默认表情符号的字典
        """
        # 构建表情符号生成提示语
        prompt = self.build_prompt(
            "describe_emoji",
            {
                "action": describe,  # 活动描述
            }
        )

        # 定义回调函数，从模型响应中提取表情符号
        def _callback(response):
            # 正则表达式：匹配大多数emoji
            emoji_pattern = u"([\U0001F600-\U0001F64F]|"   # 表情符号
            emoji_pattern += u"[\U0001F300-\U0001F5FF]|"   # 符号和图标
            emoji_pattern += u"[\U0001F680-\U0001F6FF]|"   # 运输和地图符号
            emoji_pattern += u"[\U0001F700-\U0001F77F]|"   # 午夜符号
            emoji_pattern += u"[\U0001F780-\U0001F7FF]|"   # 英镑符号
            emoji_pattern += u"[\U0001F800-\U0001F8FF]|"   # 合成扩展
            emoji_pattern += u"[\U0001F900-\U0001F9FF]|"   # 补充符号和图标
            emoji_pattern += u"[\U0001FA00-\U0001FA6F]|"   # 补充符号和图标
            emoji_pattern += u"[\U0001FA70-\U0001FAFF]|"   # 补充符号和图标
            emoji_pattern += u"[\U00002702-\U000027B0]+)"  # 杂项符号

            # 从响应中提取表情符号
            emoji = re.compile(emoji_pattern, flags=re.UNICODE).findall(response)
            if len(emoji) > 0:
                response = "Emoji: " + "".join(i for i in emoji)
            else:
                response = ""

            # 解析响应，提取表情符号并限制最多3个
            return parse_llm_output(response, ["Emoji: (.*)"])[:3]

        # 返回完整的提示语配置，默认使用思考表情
        return {"prompt": prompt, "callback": _callback, "failsafe": "💭", "retry": 1}

    def prompt_describe_event(self, subject, describe, address, emoji=None):
        """
        生成事件描述的提示语
        
        让大语言模型格式化事件描述为标准格式 (主语, 谓语, 宾语)
        
        参数:
            subject: 事件主语（通常是智能体名称）
            describe: 原始事件描述
            address: 事件发生的地址列表
            emoji: 与事件关联的表情符号（可选）
        返回:
            包含提示语、解析回调函数和默认事件对象的字典
        """
        # 构建事件描述提示语
        prompt = self.build_prompt(
            "describe_event",
            {
                "action": describe,  # 原始事件描述
            }
        )

        # 清理事件描述中的特殊字符
        e_describe = describe.replace("(", "").replace(")", "").replace("<", "").replace(">", "")
        # 移除冗余主语
        if e_describe.startswith(subject + "此时"):
            e_describe = e_describe.replace(subject + "此时", "")
        # 创建默认事件对象
        failsafe = Event(
            subject, "此时", e_describe, describe=describe, address=address, emoji=emoji
        )

        # 定义回调函数，从模型响应中提取格式化的事件描述
        def _callback(response):
            # 按行分割响应
            response_list = response.replace(")", ")\n").split("\n")
            for response in response_list:
                # 跳过过短的响应
                if len(response.strip()) < 7:
                    continue
                # 跳过格式不正确的响应（括号数量不匹配）
                if response.count("(") > 1 or response.count(")") > 1 or response.count("（") > 1 or response.count("）") > 1:
                    continue

                # 匹配事件描述的正则表达式模式
                patterns = [
                    "[\(（]<(.+?)>[,， ]+<(.+?)>[,， ]+<(.*)>[\)）]",  # 匹配"(<主语>, <谓语>, <宾语>)"格式
                    "[\(（](.+?)[,， ]+(.+?)[,， ]+(.*)[\)）]",  # 匹配"(主语, 谓语, 宾语)"格式
                ]
                # 解析响应，提取事件组成部分
                outputs = parse_llm_output(response, patterns)
                # 如果成功提取到三个部分（主语、谓语、宾语），创建并返回事件对象
                if len(outputs) == 3:
                    return Event(*outputs, describe=describe, address=address, emoji=emoji)

            # 如果无法解析，返回None
            return None

        # 返回完整的提示语配置
        return {"prompt": prompt, "callback": _callback, "failsafe": failsafe}

    def prompt_describe_object(self, obj, describe):
        """
        生成物体状态描述的提示语
        
        让大语言模型描述智能体与物体交互后的物体状态
        
        参数:
            obj: 物体名称
            describe: 交互活动的描述
        返回:
            包含提示语、解析回调函数和默认状态描述的字典
        """
        # 构建物体状态描述提示语
        prompt = self.build_prompt(
            "describe_object",
            {
                "object": obj,  # 物体名称
                "agent": self.name,  # 智能体名称
                "action": describe,  # 交互活动描述
            }
        )

        # 定义回调函数，从模型响应中提取物体状态描述
        def _callback(response):
            # 匹配物体状态描述的正则表达式模式
            patterns = [
                "<" + obj + "> ?" + "(.*)。",  # 匹配"<物体> 状态。"格式
                "<" + obj + "> ?" + "(.*)",  # 匹配"<物体> 状态"格式
            ]
            # 解析响应，提取物体状态描述
            return parse_llm_output(response, patterns)

        # 返回完整的提示语配置，默认状态为"空闲"
        return {"prompt": prompt, "callback": _callback, "failsafe": "空闲"}

    def prompt_decide_chat(self, agent, other, focus, chats):
        """
        生成决定是否开始对话的提示语
        
        让大语言模型根据智能体间关系和当前情境决定是否开始对话
        
        参数:
            agent: 主体智能体对象
            other: 目标智能体对象
            focus: 包含相关事件和想法的焦点字典
            chats: 之前的对话记录列表
        返回:
            包含提示语、解析回调函数和默认决策的字典
        """
        # 定义获取智能体状态描述的辅助函数
        def _status_des(a):
            event = a.get_event()
            if a.path:
                return f"{a.name} 正去往 {event.get_describe(False)}"
            return event.get_describe()

        # 组合焦点中的事件和想法为上下文
        context = "。".join(
            [c.describe for c in focus["events"]]
        )
        context += "\n" + "。".join([c.describe for c in focus["thoughts"]])
        
        # 获取当前日期时间
        date_str = utils.get_timer().get_date("%Y-%m-%d %H:%M:%S")
        
        # 获取之前对话的简要描述（如果有）
        chat_history = ""
        if chats:
            chat_history = f" {agent.name} 和 {other.name} 上次在 {chats[0].create} 聊过关于 {chats[0].describe} 的话题"
        
        # 获取两个智能体的当前状态描述
        a_des, o_des = _status_des(agent), _status_des(other)

        # 构建决定对话的提示语
        prompt = self.build_prompt(
            "decide_chat",
            {
                "context": context,  # 上下文信息
                "date": date_str,  # 日期时间
                "chat_history": chat_history,  # 对话历史
                "agent_status": a_des,  # 主体智能体状态
                "another_status": o_des,  # 目标智能体状态
                "agent": agent.name,  # 主体智能体名称
                "another": other.name,  # 目标智能体名称
            }
        )

        # 定义回调函数，从模型响应中提取对话决策
        def _callback(response):
            # 检查响应中是否包含否定词，如包含则返回False（不开始对话）
            if "No" in response or "no" in response or "否" in response or "不" in response:
                return False
            return True

        # 返回完整的提示语配置，默认不开始对话
        return {"prompt": prompt, "callback": _callback, "failsafe": False}

    def prompt_decide_chat_terminate(self, agent, other, chats):
        """
        生成决定是否结束对话的提示语
        
        让大语言模型根据对话内容决定是否应该结束当前对话
        
        参数:
            agent: 主体智能体对象
            other: 目标智能体对象
            chats: 当前对话中已交流的内容列表
        返回:
            包含提示语、解析回调函数和默认决策的字典
        """
        # 格式化当前对话内容
        conversation = "\n".join(["{}: {}".format(n, u) for n, u in chats])
        # 如对话尚未开始，设置默认提示
        conversation = (
            conversation or "[对话尚未开始]"
        )

        # 构建决定结束对话的提示语
        prompt = self.build_prompt(
            "decide_chat_terminate",
            {
                "conversation": conversation,  # 对话内容
                "agent": agent.name,  # 主体智能体名称
                "another": other.name,  # 目标智能体名称
            }
        )

        # 定义回调函数，从模型响应中提取对话结束决策
        def _callback(response):
            # 检查响应中是否包含否定词，如包含则返回False（不结束对话）
            if "No" in response or "no" in response or "否" in response or "不" in response:
                return False
            return True

        # 返回完整的提示语配置，默认不结束对话
        return {"prompt": prompt, "callback": _callback, "failsafe": False}

    def prompt_decide_wait(self, agent, other, focus):
        """
        生成决定是否等待的提示语
        
        让大语言模型决定智能体是否应该等待另一个智能体完成活动
        
        参数:
            agent: 主体智能体对象
            other: 目标智能体对象
            focus: 包含相关事件和想法的焦点字典
        返回:
            包含提示语、解析回调函数和默认决策的字典
        """
        # 构建示例1：应该等待的情况
        example1 = self.build_prompt(
            "decide_wait_example",
            {
                "context": "简是丽兹的室友。2022-10-25 07:05，简和丽兹互相问候了早上好。",
                "date": "2022-10-25 07:09",
                "agent": "简",
                "another": "丽兹",
                "status": "简 正要去浴室",
                "another_status": "丽兹 已经在 使用浴室",
                "action": "使用浴室",
                "another_action": "使用浴室",
                "reason": "推理：简和丽兹都想用浴室。简和丽兹同时使用浴室会很奇怪。所以，既然丽兹已经在用浴室了，对简来说最好的选择就是等着用浴室。\n",
                "answer": "答案：<选项A>",
            }
        )
        
        # 构建示例2：不需要等待的情况
        example2 = self.build_prompt(
            "decide_wait_example",
            {
                "context": "山姆是莎拉的朋友。2022-10-24 23:00，山姆和莎拉就最喜欢的电影进行了交谈。",
                "date": "2022-10-25 12:40",
                "agent": "山姆",
                "another": "莎拉",
                "status": "山姆 正要去吃午饭",
                "another_status": "莎拉 已经在 洗衣服",
                "action": "吃午饭",
                "another_action": "洗衣服",
                "reason": "推理：山姆可能会在餐厅吃午饭。莎拉可能会去洗衣房洗衣服。由于山姆和莎拉需要使用不同的区域，他们的行为并不冲突。所以，由于山姆和莎拉将在不同的区域，山姆现在继续吃午饭。\n",
                "answer": "答案：<选项B>",
            }
        )

        # 定义获取智能体状态描述的辅助函数
        def _status_des(a):
            event, loc = a.get_event(), ""
            if event.address:
                loc = " 在 {} 的 {}".format(event.address[-2], event.address[-1])
            if not a.path:
                return f"{a.name} 已经在 {event.get_describe(False)}{loc}"
            return f"{a.name} 正要去 {event.get_describe(False)}{loc}"

        # 组合焦点中的事件和想法为上下文
        context = ". ".join(
            [c.describe for c in focus["events"]]
        )
        context += "\n" + ". ".join([c.describe for c in focus["thoughts"]])

        # 构建当前任务的提示内容
        task = self.build_prompt(
            "decide_wait_example",
            {
                "context": context,  # 上下文信息
                "date": utils.get_timer().get_date("%Y-%m-%d %H:%M"),  # 日期时间
                "agent": agent.name,  # 主体智能体名称
                "another": other.name,  # 目标智能体名称
                "status": _status_des(agent),  # 主体智能体状态
                "another_status": _status_des(other),  # 目标智能体状态
                "action": agent.get_event().get_describe(False),  # 主体活动
                "another_action": other.get_event().get_describe(False),  # 目标活动
                "reason": "",  # 推理（留空）
                "answer": "",  # 答案（留空）
            }
        )

        # 构建决定等待的提示语
        prompt = self.build_prompt(
            "decide_wait",
            {
                "examples_1": example1,  # 示例1
                "examples_2": example2,  # 示例2
                "task": task,  # 当前任务
            }
        )

        # 定义回调函数，从模型响应中提取等待决策
        def _callback(response):
            # 检查响应中是否包含选项A（等待）
            return "A" in response

        # 返回完整的提示语配置，默认不等待
        return {"prompt": prompt, "callback": _callback, "failsafe": False}

    def prompt_summarize_relation(self, agent, other_name):
        """
        生成总结智能体间关系的提示语
        
        让大语言模型根据相关记忆总结两个智能体之间的关系
        
        参数:
            agent: 主体智能体对象
            other_name: 目标智能体名称
        返回:
            包含提示语、解析回调函数和默认关系描述的字典
        """
        # 获取与目标智能体相关的记忆节点，最多50条
        nodes = agent.associate.retrieve_focus([other_name], 50)

        # 构建总结关系的提示语
        prompt = self.build_prompt(
            "summarize_relation",
            {
                "context": "\n".join(["{}. {}".format(idx, n.describe) for idx, n in enumerate(nodes)]),  # 相关记忆列表
                "agent": agent.name,  # 主体智能体名称
                "another": other_name,  # 目标智能体名称
            }
        )

        # 定义回调函数，直接返回模型响应作为关系总结
        def _callback(response):
            return response

        # 返回完整的提示语配置，默认关系为"正在看着"
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": agent.name + " 正在看着 " + other_name,
        }

    def prompt_generate_chat(self, agent, other, relation, chats):
        """
        生成对话内容的提示语
        
        让大语言模型根据智能体间关系和上下文生成合适的对话内容
        
        参数:
            agent: 主体智能体对象
            other: 目标智能体对象
            relation: 智能体间关系描述
            chats: 当前对话的历史记录
        返回:
            包含提示语、解析回调函数和默认对话内容的字典
        """
        # 根据关系和目标智能体的当前活动构建焦点
        focus = [relation, other.get_event().get_describe()]
        # 如果对话历史超过4条，将最近的4条也加入焦点
        if len(chats) > 4:
            focus.append("; ".join("{}: {}".format(n, t) for n, t in chats[-4:]))
        
        # 获取与焦点相关的记忆节点，最多15条
        nodes = agent.associate.retrieve_focus(focus, 15)
        # 格式化记忆为字符串
        memory = "\n- " + "\n- ".join([n.describe for n in nodes])
        
        # 获取与目标智能体的所有对话记忆
        chat_nodes = agent.associate.retrieve_chats(other.name)
        # 筛选近期（8小时内）的对话作为背景
        pass_context = ""
        for n in chat_nodes:
            delta = utils.get_timer().get_delta(n.create)
            if delta > 480:  # 跳过超过8小时的对话
                continue
            pass_context += f"{delta} 分钟前，{agent.name} 和 {other.name} 进行过对话。{n.describe}\n"

        # 获取当前位置
        address = agent.get_tile().get_address()
        # 格式化背景信息
        if len(pass_context) > 0:
            prev_context = f'\n背景：\n"""\n{pass_context}"""\n\n'
        else:
            prev_context = ""
        # 格式化当前情境
        curr_context = (
            f"{agent.name} {agent.get_event().get_describe(False)} 时，看到 {other.name} {other.get_event().get_describe(False)}。"
        )

        # 格式化当前对话内容
        conversation = "\n".join(["{}: {}".format(n, u) for n, u in chats])
        conversation = (
            conversation or "[对话尚未开始]"
        )

        # 构建生成对话内容的提示语
        prompt = self.build_prompt(
            "generate_chat",
            {
                "agent": agent.name,  # 主体智能体名称
                "base_desc": self._base_desc(),  # 智能体基础描述
                "memory": memory,  # 相关记忆
                "address": f"{address[-2]}，{address[-1]}",  # 当前位置
                "current_time": utils.get_timer().get_date("%H:%M"),  # 当前时间
                "previous_context": prev_context,  # 背景信息
                "current_context": curr_context,  # 当前情境
                "another": other.name,  # 目标智能体名称
                "conversation": conversation,  # 对话历史
            }
        )

        # 定义回调函数，从模型响应中提取对话内容
        def _callback(response):
            # 尝试解析JSON格式的对话内容
            assert "{" in response and "}" in response
            json_content = utils.load_dict(
                "{" + response.split("{")[1].split("}")[0] + "}"
            )
            # 提取对应智能体的对话内容并清理格式
            text = json_content[agent.name].replace("\n\n", "\n").strip(" \n\"'""''")
            return text

        # 返回完整的提示语配置，默认对话内容为"嗯"
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": "嗯",
        }

    def prompt_generate_chat_check_repeat(self, agent, chats, content):
        """
        检查对话内容是否重复的提示语
        
        让大语言模型判断将要发送的对话内容是否与之前的对话重复
        
        参数:
            agent: 主体智能体对象
            chats: 当前对话的历史记录
            content: 将要发送的对话内容
        返回:
            包含提示语、解析回调函数和默认判断的字典
        """
        # 格式化当前对话内容
        conversation = "\n".join(["{}: {}".format(n, u) for n, u in chats])
        conversation = (
                conversation or "[对话尚未开始]"
        )

        # 构建检查重复的提示语
        prompt = self.build_prompt(
            "generate_chat_check_repeat",
            {
                "conversation": conversation,  # 对话历史
                "content": f"{agent.name}: {content}",  # 将要发送的内容
                "agent": agent.name,  # 智能体名称
            }
        )

        # 定义回调函数，从模型响应中提取重复判断
        def _callback(response):
            # 检查响应中是否包含否定词，如包含则返回False（不是重复内容）
            if "No" in response or "no" in response or "否" in response or "不" in response:
                return False
            return True

        # 返回完整的提示语配置，默认判断为不重复
        return {"prompt": prompt, "callback": _callback, "failsafe": False}

    def prompt_summarize_chats(self, chats):
        """
        总结对话内容的提示语
        
        让大语言模型对一段对话进行总结
        
        参数:
            chats: 需要总结的对话内容列表
        返回:
            包含提示语、解析回调函数和默认总结的字典
        """
        # 格式化对话内容
        conversation = "\n".join(["{}: {}".format(n, u) for n, u in chats])

        # 构建总结对话的提示语
        prompt = self.build_prompt(
            "summarize_chats",
            {
                "conversation": conversation,  # 对话内容
            }
        )

        # 定义回调函数，直接返回模型响应作为总结
        def _callback(response):
            return response.strip()

        # 设置默认总结，根据对话长度选择不同的默认内容
        if len(chats) > 1:
            failsafe = "{} 和 {} 之间的普通对话".format(chats[0][0], chats[1][0])
        else:
            failsafe = "{} 说的话没有得到回应".format(chats[0][0])

        # 返回完整的提示语配置
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": failsafe,
        }

    def prompt_reflect_focus(self, nodes, topk):
        """
        生成反思焦点问题的提示语
        
        让大语言模型根据记忆节点提出值得思考的重要问题
        
        参数:
            nodes: 相关记忆节点列表
            topk: 需要生成的问题数量
        返回:
            包含提示语、解析回调函数和默认问题列表的字典
        """
        # 构建反思焦点的提示语
        prompt = self.build_prompt(
            "reflect_focus",
            {
                "reference": "\n".join(["{}. {}".format(idx, n.describe) for idx, n in enumerate(nodes)]),  # 参考记忆列表
                "number": topk,  # 问题数量
            }
        )

        # 定义回调函数，从模型响应中提取问题列表
        def _callback(response):
            # 匹配问题列表的正则表达式模式
            pattern = ["^\d{1}\. (.*)", "^\d{1}\) (.*)", "^\d{1} (.*)"]
            # 解析响应，提取问题列表
            return parse_llm_output(response, pattern, mode="match_all")

        # 返回完整的提示语配置，默认问题列表
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": [
                "{} 是谁？".format(self.name),
                "{} 住在哪里？".format(self.name),
                "{} 今天要做什么？".format(self.name),
            ],
        }

    def prompt_reflect_insights(self, nodes, topk):
        """
        生成反思洞察的提示语
        
        让大语言模型根据记忆节点产生重要的洞察和见解
        
        参数:
            nodes: 相关记忆节点列表
            topk: 需要生成的洞察数量
        返回:
            包含提示语、解析回调函数和默认洞察列表的字典
        """
        # 构建反思洞察的提示语
        prompt = self.build_prompt(
            "reflect_insights",
            {
                "reference": "\n".join(["{}. {}".format(idx, n.describe) for idx, n in enumerate(nodes)]),  # 参考记忆列表
                "number": topk,  # 洞察数量
            }
        )

        # 定义回调函数，从模型响应中提取洞察列表及其关联的记忆索引
        def _callback(response):
            # 匹配洞察和关联记忆索引的正则表达式模式
            patterns = [
                "^\d{1}[\. ]+(.*)[。 ]*[\(（]+.*序号[:： ]+([\d,， ]+)[\)）]",  # 匹配"1. 洞察内容（序号: 1,2,3）"格式
                "^\d{1}[\. ]+(.*)[。 ]*[\(（]([\d,， ]+)[\)）]",  # 匹配"1. 洞察内容（1,2,3）"格式
            ]
            insights, outputs = [], parse_llm_output(
                response, patterns, mode="match_all"
            )
            # 如果成功解析洞察内容
            if outputs:
                for output in outputs:
                    if isinstance(output, str):
                        insight, node_ids = output, []
                    elif len(output) == 2:
                        insight, reason = output
                        # 将字符串索引转换为整数并获取对应的节点ID
                        indices = [int(e.strip()) for e in reason.split(",")]
                        node_ids = [nodes[i].node_id for i in indices if i < len(nodes)]
                    # 添加洞察及其关联的节点ID
                    insights.append([insight.strip(), node_ids])
                return insights
            raise Exception("Can not find insights")

        # 返回完整的提示语配置，默认洞察列表
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": [
                [
                    "{} 在考虑下一步该做什么".format(self.name),
                    [nodes[0].node_id],
                ]
            ],
        }

    def prompt_reflect_chat_planing(self, chats):
        """
        生成对话后行动规划反思的提示语
        
        让大语言模型根据对话内容思考后续可能的行动计划
        
        参数:
            chats: 对话内容列表
        返回:
            包含提示语、解析回调函数和默认反思的字典
        """
        # 格式化对话内容
        all_chats = "\n".join(["{}: {}".format(n, c) for n, c in chats])

        # 构建对话后规划反思的提示语
        prompt = self.build_prompt(
            "reflect_chat_planing",
            {
                "conversation": all_chats,  # 对话内容
                "agent": self.name,  # 智能体名称
            }
        )

        # 定义回调函数，直接返回模型响应作为反思内容
        def _callback(response):
            return response

        # 返回完整的提示语配置，默认反思为"进行了一次对话"
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": f"{self.name} 进行了一次对话",
        }

    def prompt_reflect_chat_memory(self, chats):
        """
        生成对话记忆反思的提示语
        
        让大语言模型根据对话内容总结重要信息，形成记忆
        
        参数:
            chats: 对话内容列表
        返回:
            包含提示语、解析回调函数和默认记忆的字典
        """
        # 格式化对话内容
        all_chats = "\n".join(["{}: {}".format(n, c) for n, c in chats])

        # 构建对话记忆反思的提示语
        prompt = self.build_prompt(
            "reflect_chat_memory",
            {
                "conversation": all_chats,  # 对话内容
                "agent": self.name,  # 智能体名称
            }
        )

        # 定义回调函数，直接返回模型响应作为记忆内容
        def _callback(response):
            return response

        # 返回完整的提示语配置，默认记忆为"进行了一次对话"
        return {
            "prompt": prompt,
            "callback": _callback,
            # "failsafe": f"{self.name} had a sonversation",
            "failsafe": f"{self.name} 进行了一次对话",
        }

    def prompt_retrieve_plan(self, nodes):
        """
        从记忆中检索计划的提示语
        
        让大语言模型从记忆节点中提取智能体的计划
        
        参数:
            nodes: 记忆节点列表
        返回:
            包含提示语、解析回调函数和默认计划列表的字典
        """
        # 格式化记忆节点为时间戳+描述的格式
        statements = [
            n.create.strftime("%Y-%m-%d %H:%M") + ": " + n.describe for n in nodes
        ]

        # 构建检索计划的提示语
        prompt = self.build_prompt(
            "retrieve_plan",
            {
                "description": "\n".join(statements),  # 记忆描述列表
                "agent": self.name,  # 智能体名称
                "date": utils.get_timer().get_date("%Y-%m-%d"),  # 当前日期
            }
        )

        # 定义回调函数，从模型响应中提取计划列表
        def _callback(response):
            # 匹配计划列表的正则表达式模式
            pattern = [
                "^\d{1,2}\. (.*)。",  # 匹配"1. 计划内容。"格式
                "^\d{1,2}\. (.*)",   # 匹配"1. 计划内容"格式
                "^\d{1,2}\) (.*)。",  # 匹配"1) 计划内容。"格式
                "^\d{1,2}\) (.*)",   # 匹配"1) 计划内容"格式
            ]
            # 解析响应，提取计划列表
            return parse_llm_output(response, pattern, mode="match_all")

        # 返回完整的提示语配置，默认计划为随机选择的5条记忆描述
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": [r.describe for r in random.choices(nodes, k=5)],
        }

    def prompt_retrieve_thought(self, nodes):
        """
        从记忆中检索思考的提示语
        
        让大语言模型从记忆节点中提取智能体的思考内容
        
        参数:
            nodes: 记忆节点列表
        返回:
            包含提示语、解析回调函数和默认思考内容的字典
        """
        # 格式化记忆节点为时间戳+描述的格式
        statements = [
            n.create.strftime("%Y-%m-%d %H:%M") + "：" + n.describe for n in nodes
        ]

        # 构建检索思考的提示语
        prompt = self.build_prompt(
            "retrieve_thought",
            {
                "description": "\n".join(statements),  # 记忆描述列表
                "agent": self.name,  # 智能体名称
            }
        )

        # 定义回调函数，直接返回模型响应作为思考内容
        def _callback(response):
            return response

        # 返回完整的提示语配置，默认思考为应该遵循昨天的日程
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": "{} 应该遵循昨天的日程".format(self.name),
        }

    def prompt_retrieve_currently(self, plan_note, thought_note):
        """
        从计划和思考中检索当前状态的提示语
        
        让大语言模型根据智能体的计划和思考推断当前状态
        
        参数:
            plan_note: 计划记录列表
            thought_note: 思考记录
        返回:
            包含提示语、解析回调函数和默认状态的字典
        """
        # 获取昨天的日期时间戳
        time_stamp = (
            utils.get_timer().get_date() - datetime.timedelta(days=1)
        ).strftime("%Y-%m-%d")

        # 构建检索当前状态的提示语
        prompt = self.build_prompt(
            "retrieve_currently",
            {
                "agent": self.name,  # 智能体名称
                "time": time_stamp,  # 昨天的日期
                "currently": self.currently,  # 当前状态描述
                "plan": ". ".join(plan_note),  # 计划记录
                "thought": thought_note,  # 思考记录
                "current_time": utils.get_timer().get_date("%Y-%m-%d"),  # 当前日期
            }
        )

        # 定义回调函数，从模型响应中提取状态描述
        def _callback(response):
            # 匹配状态描述的正则表达式模式
            pattern = [
                "^状态: (.*)。",  # 匹配"状态: 内容。"格式
                "^状态: (.*)",   # 匹配"状态: 内容"格式
            ]
            # 解析响应，提取状态描述
            return parse_llm_output(response, pattern)

        # 返回完整的提示语配置，默认状态为当前状态
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": self.currently,
        }
    def prompt_generate_chat_with_rag(self, agent, other, relation, chats, medical_cases):
        """基于医疗RAG检索结果生成医生对话
        
        Args:
            agent: 当前智能体（医生）
            other: 对话对象（患者）
            relation: 智能体之间的关系描述
            chats: 历史对话记录
            medical_cases: 医疗案例检索结果
        """
        # 构建对话焦点，包括关系描述和当前事件
        focus = [relation, other.get_event().get_describe()]
        # 如果历史对话超过4轮，添加最近4轮对话作为上下文
        if len(chats) > 4:
            focus.append("; ".join("{}: {}".format(n, t) for n, t in chats[-4:]))
        
        # 从记忆中检索相关节点
        nodes = agent.associate.retrieve_focus(focus, 15)
        # 将记忆节点转换为文本格式
        memory = "\n- " + "\n- ".join([n.describe for n in nodes])
        
        # 检索与对话对象的历史聊天记录
        chat_nodes = agent.associate.retrieve_chats(other.name)
        pass_context = ""
        # 处理历史对话上下文，只保留8小时内的对话
        for n in chat_nodes:
            delta = utils.get_timer().get_delta(n.create)
            if delta > 480:  # 480分钟 = 8小时
                continue
            pass_context += f"{delta} 分钟前，{agent.name} 和 {other.name} 进行过对话。{n.describe}\n"

        # 获取当前位置信息
        address = agent.get_tile().get_address()
        # 构建历史对话背景
        if len(pass_context) > 0:
            prev_context = f'\n背景：\n"""\n{pass_context}"""\n\n'
        else:
            prev_context = ""
        
        # 构建当前场景描述
        curr_context = (
            f"{agent.name} {agent.get_event().get_describe(False)} 时，看到 {other.name} {other.get_event().get_describe(False)}。"
        )

        # 将历史对话转换为文本格式
        conversation = "\n".join(["{}: {}".format(n, u) for n, u in chats])
        conversation = (
            conversation or "[对话尚未开始]"
        )

        # 构建完整的提示模板
        prompt = self.build_prompt(
            "generate_chat_with_rag",
            {
                "agent": agent.name,  # 医生名称
                "base_desc": self._base_desc(),  # 医生基本描述
                "memory": memory,  # 相关记忆
                "address": f"{address[-2]}，{address[-1]}",  # 当前位置
                "current_time": utils.get_timer().get_date("%H:%M"),  # 当前时间
                "previous_context": prev_context,  # 历史对话背景
                "current_context": curr_context,  # 当前场景
                "another": other.name,  # 患者名称
                "conversation": conversation,  # 对话历史
                "medical_cases": medical_cases  # 医疗案例
            }
        )

        def _callback(response):
            """处理LLM返回的响应
            
            将JSON格式的响应转换为纯文本对话内容
            """
            assert "{" in response and "}" in response
            # 提取JSON内容
            json_content = utils.load_dict(
                "{" + response.split("{")[1].split("}")[0] + "}"
            )
            # 清理文本格式
            text = json_content[agent.name].replace("\n\n", "\n").strip(" \n\"'""''")
            return text

        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": "让我们做更详细的检查以确认诊断。",  # 默认回复
        }

    def prompt_describe_symptoms(self, patient, doctor):
        """让病人描述症状的函数
        
        Args:
            patient: 患者智能体
            doctor: 医生智能体
        """
        # 构建患者背景信息
        context = {
            "name": self.name,  # 患者名称
            "currently": self.currently,  # 当前状态
            "age": self.config["age"],  # 年龄
            "innate": self.config["innate"],  # 性格特征
            "learned": self.config["learned"],  # 背景知识
            "doctor": doctor.name  # 医生名称
        }
        
        # 构建症状描述提示
        prompt = self.build_prompt(
            template="describe_symptoms",
            data={"context": context}
        )
        
        def _callback(response):
            """处理患者描述的症状文本"""
            return response.strip()
            
        return {
            "prompt": prompt,
            "callback": _callback,
            # 默认症状描述，用于生成失败时的备选回答
            "failsafe": "我最近感到胸闷、气短，尤其是在活动后更明显。这种情况已经持续了大约两周。在走路或上楼梯时症状会加重，休息后能稍微缓解。有时还会伴有轻微的头晕和疲劳感。"
        }

    def prompt_provide_diagnosis(self, doctor, symptoms, diagnostic_info):
        """医生根据症状和相关病例提供诊断
        
        Args:
            doctor: 医生智能体
            symptoms: 患者描述的症状
            diagnostic_info: 诊断支持信息（包含相关病例）
        """
        # 构建医生背景信息
        context = {
            "name": self.name,  # 医生名称
            "currently": self.currently,  # 当前状态
            "age": self.config["age"],  # 年龄
            "innate": self.config["innate"],  # 性格特征
            "learned": self.config["learned"]  # 专业背景
        }
        
        # 将相关病例格式化为字符串
        success_cases = "\n".join(diagnostic_info["relevant_cases"]["success_cases"]) if diagnostic_info["relevant_cases"]["success_cases"] else "无相关成功案例"
        failure_cases = "\n".join(diagnostic_info["relevant_cases"]["failure_cases"]) if diagnostic_info["relevant_cases"]["failure_cases"] else "无相关失败案例"
        
        prompt = self.build_prompt(
            template="provide_diagnosis",
            data={
                "context": context,
                "symptoms": symptoms,
                "success_cases": success_cases,
                "failure_cases": failure_cases
            }
        )
        
        def _callback(response):
            return response.strip()
            
        return {
            "prompt": prompt,
            "callback": _callback,
            "failsafe": "根据您描述的症状，我初步判断这可能是冠心病稳定型心绞痛。主要依据是：\n1. 您出现了典型的胸闷、气短症状\n2. 症状在活动后加重，休息后缓解\n3. 同时伴有头晕和疲劳感\n\n建议的治疗方案：\n1. 开具硝酸甘油，必要时含服\n2. 考虑使用β受体阻滞剂\n3. 进行调脂治疗\n4. 改善生活方式，包括：\n   - 戒烟限酒\n   - 控制饮食\n   - 适量运动\n   - 保持心情舒畅\n\n需要注意的事项：\n1. 随身携带硝酸甘油\n2. 避免剧烈运动\n3. 保持规律作息\n4. 定期复查\n\n建议您近期完成一些必要的检查，包括心电图、血脂检查等，以便更准确地评估病情。"
        }

    def _chat_with(self, other, focus):
        if len(self.schedule.daily_schedule) < 1 or len(other.schedule.daily_schedule) < 1:
            # initializing
            return False
        if self._skip_react(other):
            return False
        if other.path:
            return False
        if self.get_event().fit(predicate="对话") or other.get_event().fit(predicate="对话"):
            return False

        chats = self.associate.retrieve_chats(other.name)
        if chats:
            delta = utils.get_timer().get_delta(chats[0].create)
            self.logger.info(
                "retrieved chat between {} and {}({} min):\n{}".format(
                    self.name, other.name, delta, chats[0]
                )
            )
            if delta < 60:
                return False

        if not self.completion("decide_chat", self, other, focus, chats):
            return False

        self.logger.info("{} decides chat with {}".format(self.name, other.name))
        start, chats = utils.get_timer().get_date(), []
        relations = [
            self.completion("summarize_relation", self, other.name),
            other.completion("summarize_relation", other, self.name),
        ]

        # 医生-患者对话处理
        is_medical_chat = False
        medical_case_results = None
        doctor = None
        patient = None
        
        # 确定医生和患者角色
        if hasattr(self, 'status'):
            if self.status.get('is_doctor') and hasattr(other, 'status') and other.status.get('is_patient'):
                is_medical_chat = True
                doctor = self
                patient = other
            elif self.status.get('is_patient') and hasattr(other, 'status') and other.status.get('is_doctor'):
                is_medical_chat = True
                doctor = other
                patient = self

        if is_medical_chat:
            self.logger.info(f"医患对话: {doctor.name}(医生) 和 {patient.name}(患者)")

        # 增加对话轮次
        max_chat_rounds = 6 if is_medical_chat else self.chat_iter

        for i in range(max_chat_rounds):
            # 患者描述症状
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
            else:
                chats.append((self.name, text))

            # 如果是医患对话，医生需要查询医疗案例库
            if is_medical_chat and doctor and doctor.medical_rag:
                # 获取患者最新一轮的症状描述
                patient_last_message = chats[-1][1]
                
                # 使用患者的症状进行案例检索
                symptom_description = patient.status.get('symptoms', '') + " " + patient_last_message
                medical_case_results = doctor.medical_rag.search(symptom_description, top_k=3)
                self.logger.info(f"检索到的医疗案例数量: {len(medical_case_results)}")

            # 医生回复，包含从案例库中检索的内容
            if is_medical_chat and medical_case_results and doctor and doctor.medical_rag:
                # 在这里，我们需要将案例库信息传递给医生的聊天生成函数
                formatted_cases = doctor.medical_rag.format_results(medical_case_results)
                text = other.completion(
                    "generate_chat_with_rag", other, self, relations[1], chats, formatted_cases
                )
            else:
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

        # 生成对话记录的唯一键，格式为"年月日-时:分"
        key = utils.get_timer().get_date("%Y%m%d-%H:%M")
        
        # 如果该时间点还没有对话记录，初始化一个空列表
        if key not in self.conversation.keys():
            self.conversation[key] = []
            
        # 将当前对话添加到对话记录中
        # 格式为: "说话者 -> 接收者 @ 对话地点": [对话内容列表]
        self.conversation[key].append({f"{self.name} -> {other.name} @ {'，'.join(self.get_event().address)}": chats})

        # 记录对话日志，包含对话双方和完整的对话内容
        self.logger.info(
            "{} and {} has chats\n  {}".format(
                self.name,
                other.name,
                "\n  ".join(["{}: {}".format(n, c) for n, c in chats]),  # 将对话内容格式化为"说话者: 内容"的形式
            )
        )
        
        # 生成对话摘要，用于后续的记忆和计划
        chat_summary = self.completion("summarize_chats", chats)
        
        # 计算对话持续时间（分钟）
        # 假设每个字符平均需要0.25秒（240字符/分钟）来阅读
        duration = int(sum([len(c[1]) for c in chats]) / 240)
        
        # 将对话安排到日程中
        # 参数包括：对话内容、对话摘要、开始时间、持续时间和对话对象
        self.schedule_chat(
            chats, chat_summary, start, duration, other
        )
        return True
