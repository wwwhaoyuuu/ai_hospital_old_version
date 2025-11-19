"""generative_agents.game模块，游戏核心引擎，管理整个模拟系统"""

import os
import copy

from modules.utils import GenerativeAgentsMap, GenerativeAgentsKey
from modules import utils
from .maze import Maze
from .agent import Agent


class Game:
    """
    游戏核心类，负责管理整个模拟系统
    包括地图环境、智能体管理、数据存储等功能
    """

    def __init__(self, name, static_root, config, conversation, logger=None):
        """
        初始化游戏实例
        
        参数:
            name: 模拟名称，用于标识不同的游戏实例
            static_root: 静态资源根目录，用于加载地图和智能体配置
            config: 游戏配置，包含地图、智能体、时间等信息
            conversation: 对话历史记录字典，用于断点恢复
            logger: 日志记录器，如果为None则使用默认记录器
        """
        self.name = name  # 保存模拟名称
        self.static_root = static_root  # 保存静态资源路径
        self.record_iterval = config.get("record_iterval", 30)  # 记录间隔，默认30分钟
        self.logger = logger or utils.IOLogger()  # 设置日志记录器，如未提供则使用默认记录器
        self.maze = Maze(self.load_static(config["maze"]["path"]), self.logger)  # 创建地图实例
        self.conversation = conversation  # 保存对话历史
        self.agents = {}  # 初始化智能体字典
        
        # 获取基础智能体配置，如果存在
        if "agent_base" in config:
            agent_base = config["agent_base"]
        else:
            agent_base = {}
            
        # 创建存储根目录，用于保存智能体的记忆和数据
        storage_root = os.path.join(f"results/checkpoints/{name}", "storage")
        if not os.path.isdir(storage_root):
            os.makedirs(storage_root)
            
        # 遍历并创建所有智能体实例
        for name, agent in config["agents"].items():
            # 合并基础配置和智能体特定配置
            agent_config = utils.update_dict(
                copy.deepcopy(agent_base), self.load_static(agent["config_path"])
            )
            # 再次更新配置，确保特定配置覆盖基础配置
            agent_config = utils.update_dict(agent_config, agent)

            # 设置智能体的存储路径
            agent_config["storage_root"] = os.path.join(storage_root, name)
            # 创建智能体实例并存储在agents字典中
            self.agents[name] = Agent(agent_config, self.maze, self.conversation, self.logger)

    def get_agent(self, name):
        """
        获取指定名称的智能体
        
        参数:
            name: 智能体名称
        返回:
            对应的Agent实例
        """
        return self.agents[name]

    def agent_think(self, name, status):
        """
        让指定智能体思考并返回行动计划
        
        参数:
            name: 智能体名称
            status: 智能体当前状态字典，包含位置和路径信息
        返回:
            包含行动计划和状态信息的字典
        """
        # 获取智能体并调用其思考方法
        agent = self.get_agent(name)
        plan = agent.think(status, self.agents)
        
        # 收集智能体的详细信息用于日志记录和状态追踪
        info = {
            "currently": agent.scratch.currently,  # 当前活动描述
            "associate": agent.associate.abstract(),  # 记忆联想网络摘要
            "concepts": {c.node_id: c.abstract() for c in agent.concepts},  # 所有概念的摘要
            "chats": [
                {"name": "self" if n == agent.name else n, "chat": c}
                for n, c in agent.chats
            ],  # 对话记录
            "action": agent.action.abstract(),  # 当前行动摘要
            "schedule": agent.schedule.abstract(),  # 日程安排摘要
            "address": agent.get_tile().get_address(as_list=False),  # 当前位置地址
        }
        
        # 检查是否需要记录状态（基于时间间隔）
        if (
            utils.get_timer().daily_duration() - agent.last_record
        ) > self.record_iterval:
            info["record"] = True
            agent.last_record = utils.get_timer().daily_duration()
        else:
            info["record"] = False
            
        # 如果有LLM模型可用，添加模型使用情况摘要
        if agent.llm_available():
            info["llm"] = agent._llm.get_summary()
            
        # 创建日志标题并记录智能体状态
        title = "{}.summary @ {}".format(
            name, utils.get_timer().get_date("%Y%m%d-%H:%M:%S")
        )
        self.logger.info("\n{}\n{}\n".format(utils.split_line(title), agent))
        
        # 返回行动计划和信息摘要
        return {"plan": plan, "info": info}

    def load_static(self, path):
        """
        加载静态资源文件
        
        参数:
            path: 资源文件相对路径
        返回:
            加载的数据字典
        """
        return utils.load_dict(os.path.join(self.static_root, path))

    def reset_game(self, keys):
        """
        重置游戏状态，为所有智能体初始化LLM模型
        
        参数:
            keys: API密钥字典，用于初始化大语言模型
        """
        # 遍历所有智能体并重置
        for a_name, agent in self.agents.items():
            agent.reset(keys)
            # 记录重置状态
            title = "{}.reset".format(a_name)
            self.logger.info("\n{}\n{}\n".format(utils.split_line(title), agent))


def create_game(name, static_root, config, conversation, logger=None):
    """
    创建并初始化游戏实例
    
    参数:
        name: 模拟名称
        static_root: 静态资源根目录
        config: 游戏配置
        conversation: 对话历史
        logger: 日志记录器
    返回:
        创建的Game实例
    """
    # 设置全局时间器
    utils.set_timer(**config.get("time", {}))
    # 创建游戏实例并存储在全局映射中
    GenerativeAgentsMap.set(GenerativeAgentsKey.GAME, Game(name, static_root, config, conversation, logger=logger))
    # 返回刚创建的游戏实例
    return GenerativeAgentsMap.get(GenerativeAgentsKey.GAME)


def get_game():
    """
    获取全局游戏实例
    
    返回:
        全局存储的Game实例
    """
    return GenerativeAgentsMap.get(GenerativeAgentsKey.GAME)
