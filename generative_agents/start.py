import os
import copy
import json
import argparse
import datetime

from dotenv import load_dotenv, find_dotenv

from modules.game import create_game, get_game
from modules import utils

# 定义虚拟小镇中所有智能体的名称列表，按角色类型分组
personas = [
	# 住院部    
    # "阿伊莎", "克劳斯", # 护士, 其中阿伊莎是护士长
    # "玛丽亚", "沃尔夫冈",  # 住院医师
    # 导诊区
    "卡门", "塔玛拉",  # 导诊员,同时充当分类器
    # "埃迪", "山本百合子", # 急诊科，一个护士，一个医生
    # 主要科室区
    "亚瑟", "伊莎贝拉",  # 药剂科
    "亚当", # 放射科
    "梅", "约翰", # 内科
    "简", "汤姆",  # 普通外科
    "山姆", "詹妮弗",  # 儿科
    "弗朗西斯科", "海莉", # 眼科
    "拉吉夫", "拉托亚",  # 耳喉鼻科
    "阿比盖尔", "卡洛斯", # 牙科
    "乔治", "瑞恩",  # 妇产科
]

class SimulateServer:
    """
    模拟服务器类，负责管理整个虚拟小镇的模拟过程
    包括初始化环境、控制模拟步骤、保存模拟状态等功能
    """
    def __init__(self, name, static_root, checkpoints_folder, config, start_step=0, verbose="info", log_file=""):
        """
        初始化模拟服务器
        
        参数:
            name: 模拟名称，用于标识不同的模拟实例
            static_root: 静态资源根目录，用于加载地图和智能体配置
            checkpoints_folder: 检查点文件夹，用于保存模拟状态
            config: 模拟配置，包含时间、智能体、地图等信息
            start_step: 起始步数，用于断点恢复
            verbose: 日志详细程度
            log_file: 日志文件名
        """
        self.name = name
        self.static_root = static_root
        self.checkpoints_folder = checkpoints_folder

        # 保存配置，用于断点恢复
        self.config = config

        # 确保检查点文件夹存在
        os.makedirs(checkpoints_folder, exist_ok=True)

        # 载入历史对话数据（用于断点恢复）
        self.conversation_log = f"{checkpoints_folder}/conversation.json"
        if os.path.exists(self.conversation_log):
            with open(self.conversation_log, "r", encoding="utf-8") as f:
                conversation = json.load(f)
        else:
            conversation = {}

        # 设置日志记录器，可以输出到文件或控制台
        if len(log_file) > 0:
            self.logger = utils.create_file_logger(f"{checkpoints_folder}/{log_file}", verbose)
        else:
            self.logger = utils.create_io_logger(verbose)

        # 创建游戏实例并重置，传入API密钥用于LLM调用
        game = create_game(name, static_root, config, conversation, logger=self.logger)
        game.reset_game(keys=config["api_keys"])

        # 获取全局游戏实例和地图信息
        self.game = get_game()
        self.tile_size = self.game.maze.tile_size
        
        # 初始化智能体状态字典，记录每个智能体的位置和路径
        self.agent_status = {}
        if "agent_base" in config:
            agent_base = config["agent_base"]
        else:
            agent_base = {}
            
        # 遍历所有智能体，设置其初始状态
        for agent_name, agent in config["agents"].items():
            agent_config = copy.deepcopy(agent_base)
            agent_config.update(self.load_static(agent["config_path"]))
            self.agent_status[agent_name] = {
                "coord": agent_config["coord"],  # 坐标位置
                "path": [],                       # 行动路径
            }
            
        # 获取所有智能体中思考间隔的最大值，用于控制模拟节奏
        self.think_interval = max(
            a.think_config["interval"] for a in self.game.agents.values()
        )
        self.start_step = start_step

    def simulate(self, step, stride=0):
        """
        执行模拟过程
        
        参数:
            step: 模拟步数，表示要执行多少个模拟周期
            stride: 每步的时间跨度（分钟），控制模拟时间的推进速度
        """
        # 获取时间控制器
        timer = utils.get_timer()
        
        # 从起始步开始，执行指定步数的模拟
        for i in range(self.start_step, self.start_step + step):
            # 输出当前模拟步骤和时间信息
            title = "Simulate Step[{}/{}, time: {}]".format(i+1, self.start_step + step, timer.get_date())
            self.logger.info("\n" + utils.split_line(title, "="))
            
            # 遍历每个智能体，让它们思考并执行行动
            for name, status in self.agent_status.items():
                # 调用智能体的思考方法，获取行动计划
                plan = self.game.agent_think(name, status)["plan"]
                agent = self.game.get_agent(name)
                
                # 确保智能体存在于配置中
                if name not in self.config["agents"]:
                    self.config["agents"][name] = {}
                    
                # 更新智能体配置
                self.config["agents"][name].update(agent.to_dict())
                
                # 如果智能体有路径计划，更新其位置和路径
                if plan.get("path"):
                    status["coord"], status["path"] = plan["path"][-1], []
                    
                # 更新配置中的智能体坐标
                self.config["agents"][name].update(
                    # {"coord": status["coord"], "path": plan["path"]}
                    {"coord": status["coord"]}
                )

            # 获取当前模拟时间
            sim_time = timer.get_date("%Y%m%d-%H:%M")
            
            # 更新配置中的时间和步数信息
            self.config.update(
                {
                    "time": sim_time,
                    "step": i + 1,
                }
            )
            
            # 保存智能体活动数据到JSON文件
            with open(f"{self.checkpoints_folder}/simulate-{sim_time.replace(':', '')}.json", "w", encoding="utf-8") as f:
                f.write(json.dumps(self.config, indent=2, ensure_ascii=False))
                
            # 保存对话数据到JSON文件
            with open(f"{self.checkpoints_folder}/conversation.json", "w", encoding="utf-8") as f:
                f.write(json.dumps(self.game.conversation, indent=2, ensure_ascii=False))

            # 如果设置了步幅，推进模拟时间
            if stride > 0:
                timer.forward(stride)

    def load_static(self, path):
        """
        加载静态资源文件（配置文件等）
        
        参数:
            path: 资源文件路径
        返回:
            加载的字典数据
        """
        return utils.load_dict(os.path.join(self.static_root, path))


# 从存档数据中载入配置，用于断点恢复
def get_config_from_log(checkpoints_folder):
    """
    从检查点文件夹中找到最新的模拟状态文件，用于断点恢复
    
    参数:
        checkpoints_folder: 检查点文件夹路径
    返回:
        配置字典，用于恢复模拟状态，如果没有找到则返回None
    """
    # 获取文件夹中所有文件并排序
    files = sorted(os.listdir(checkpoints_folder))

    # 筛选出JSON文件（排除对话记录文件）
    json_files = list()
    for file_name in files:
        if file_name.endswith(".json") and file_name != "conversation.json":
            json_files.append(os.path.join(checkpoints_folder, file_name))

    # 如果没有找到状态文件，返回None
    if len(json_files) < 1:
        return None

    # 加载最新的状态文件
    with open(json_files[-1], "r", encoding="utf-8") as f:
        config = json.load(f)

    # 设置资源根路径
    assets_root = os.path.join("assets", "village")

    # 处理时间信息：从上次保存的时间点推进一个步幅
    start_time = datetime.datetime.strptime(config["time"], "%Y%m%d-%H:%M")
    start_time += datetime.timedelta(minutes=config["stride"])
    config["time"] = {"start": start_time.strftime("%Y%m%d-%H:%M")}
    
    # 处理智能体配置路径
    agents = config["agents"]
    for a in agents:
        config["agents"][a]["config_path"] = os.path.join(assets_root, "agents", a.replace(" ", "_"), "agent.json")

    return config


# 为新游戏创建配置
def get_config(start_time="20240213-09:30", stride=15, agents=None):
    """
    创建新模拟的配置
    
    参数:
        start_time: 模拟的起始时间
        stride: 每步的时间跨度（分钟）
        agents: 参与模拟的智能体列表
    返回:
        配置字典，用于创建新的模拟
    """
    # 加载基础配置文件
    with open("data/config.json", "r", encoding="utf-8") as f:
        json_data = json.load(f)
        agent_config = json_data["agent"]

    # 设置资源根路径
    assets_root = os.path.join("assets", "village")
    
    # 创建基础配置
    config = {
        "stride": stride,
        "time": {"start": start_time},
        "maze": {"path": os.path.join(assets_root, "maze.json")},
        "agent_base": agent_config,
        "agents": {},
        "api_keys": json_data["api_keys"],
    }
    
    # 为每个智能体添加配置
    for a in agents:
        config["agents"][a] = {
            "config_path": os.path.join(
                assets_root, "agents", a.replace(" ", "_"), "agent.json"
            ),
        }
    return config


# 加载环境变量
load_dotenv(find_dotenv())

# 设置命令行参数解析器
parser = argparse.ArgumentParser(description="console for village")
parser.add_argument("--name", type=str, default="", help="The simulation name")
parser.add_argument("--start", type=str, default="20240213-09:30", help="The starting time of the simulated ville")
parser.add_argument("--resume", action="store_true", help="Resume running the simulation")
parser.add_argument("--step", type=int, default=10, help="The simulate step")
parser.add_argument("--stride", type=int, default=10, help="The step stride in minute")
parser.add_argument("--verbose", type=str, default="debug", help="The verbose level")
parser.add_argument("--log", type=str, default="", help="Name of the log file")
args = parser.parse_args()


if __name__ == "__main__":
    # 设置检查点路径
    checkpoints_path = "results/checkpoints"

    # 获取模拟名称，如果未通过命令行指定则要求用户输入
    name = args.name
    if len(name) < 1:
        name = input("Please enter a simulation name (e.g. sim-test): ")

    # 处理恢复/新建模式
    resume = args.resume
    if resume:
        # 恢复模式：检查指定的模拟是否存在
        while not os.path.exists(f"{checkpoints_path}/{name}"):
            name = input(f"'{name}' doesn't exists, please re-enter the simulation name: ")
    else:
        # 新建模式：检查名称是否已被使用
        while os.path.exists(f"{checkpoints_path}/{name}"):
            name = input(f"The name '{name}' already exists, please enter a new name: ")

    # 设置检查点文件夹路径
    checkpoints_folder = f"{checkpoints_path}/{name}"

    # 获取起始时间
    start_time = args.start
    if resume:
        # 恢复模式：从检查点加载配置
        sim_config = get_config_from_log(checkpoints_folder)
        if sim_config is None:
            print("No checkpoint file found to resume running.")
            exit(0)
        start_step = sim_config["step"]
    else:
        # 新建模式：创建新配置
        sim_config = get_config(start_time, args.stride, personas)
        start_step = 0

    # 设置静态资源根路径
    static_root = "frontend/static"

    # 创建模拟服务器实例
    server = SimulateServer(name, static_root, checkpoints_folder, sim_config, start_step, args.verbose, args.log)
    
    # 启动模拟
    server.simulate(args.step, args.stride)
