"""generative_agents.maze模块，实现虚拟小镇的地图系统和位置导航功能"""

import random
from itertools import product

from modules import utils
from modules.memory.event import Event


class Tile:
    """
    地图格子类，代表地图上的一个位置单元
    包含位置坐标、地址信息和事件存储功能
    """
    def __init__(
        self,
        coord,
        world,
        address_keys,
        address=None,
        collision=False,
    ):
        """
        初始化地图格子
        
        参数:
            coord: 格子坐标 (x, y)
            world: 世界名称
            address_keys: 地址层级关键字列表，如 ["world", "sector", "arena", "game_object"]
            address: 格子地址列表，如果为空则只包含world
            collision: 是否为碰撞格子（不可通行）
        """
        # 地址层级顺序: world(世界), sector(区域), arena(场所), game_object(物体)
        self.coord = coord  # 格子坐标
        self.address = [world]  # 初始地址只包含世界名称
        if address:
            self.address += address  # 如果提供了额外地址，则添加到地址列表
        self.address_keys = address_keys  # 地址层级关键字列表
        self.address_map = dict(zip(address_keys[: len(self.address)], self.address))  # 地址映射字典
        self.collision = collision  # 是否为碰撞格子
        self.event_cnt = 0  # 事件计数器
        self._events = {}  # 事件字典，存储格子上的所有事件
        
        # 如果地址包含四个层级(完整地址)，则自动添加一个对象事件
        if len(self.address) == 4:
            self.add_event(Event(self.address[-1], address=self.address))

    def abstract(self):
        """
        生成格子的摘要信息
        
        返回:
            包含格子地址和事件信息的字典
        """
        # 格式化地址字符串
        address = ":".join(self.address)
        if self.collision:
            address += "(collision)"  # 如果是碰撞格子，则标记
        
        # 返回格子摘要信息
        return {
            "coord[{},{}]".format(self.coord[0], self.coord[1]): address,
            "events": {k: str(v) for k, v in self.events.items()},  # 转换事件为字符串
        }

    def __str__(self):
        """
        生成格子的字符串表示
        
        返回:
            格式化的格子信息字符串
        """
        return utils.dump_dict(self.abstract())

    def __eq__(self, other):
        """
        比较两个格子是否相等
        
        参数:
            other: 另一个格子对象
        返回:
            如果坐标相同则返回True，否则返回False
        """
        if isinstance(other, Tile):
            return hash(self.coord) == hash(other.coord)
        return False

    def get_events(self):
        """
        获取格子上的所有事件
        
        返回:
            事件对象列表
        """
        return self.events.values()

    def add_event(self, event):
        """
        添加事件到格子
        
        参数:
            event: 要添加的事件对象或事件列表
        返回:
            添加的事件对象
        """
        # 如果输入是元组或列表，将其转换为事件对象
        if isinstance(event, (tuple, list)):
            event = Event.from_list(event)
            
        # 只有当事件与现有事件都不同时才添加
        if all(e != event for e in self._events.values()):
            self._events["e_" + str(self.event_cnt)] = event
            self.event_cnt += 1
        return event

    def remove_events(self, subject=None, event=None):
        """
        移除格子上的事件
        
        参数:
            subject: 事件主体（可选），如果指定则移除该主体的所有事件
            event: 特定事件对象（可选），如果指定则移除该事件
        返回:
            被移除的事件字典
        """
        # 收集要移除的事件
        r_events = {}
        for tag, eve in self._events.items():
            if subject and eve.subject == subject:
                r_events[tag] = eve
            if event and eve == event:
                r_events[tag] = eve
                
        # 从事件字典中移除收集到的事件
        for r_eve in r_events:
            self._events.pop(r_eve)
            
        return r_events

    def update_events(self, event, match="subject"):
        """
        更新格子上的事件
        
        参数:
            event: 新事件对象
            match: 匹配方式，默认按主体匹配
        返回:
            更新的事件字典
        """
        # 收集并更新匹配的事件
        u_events = {}
        for tag, eve in self._events.items():
            if match == "subject" and eve.subject == event.subject:
                self._events[tag] = event  # 用新事件替换旧事件
                u_events[tag] = event
        return u_events

    def has_address(self, key):
        """
        检查格子是否有指定层级的地址
        
        参数:
            key: 地址层级关键字
        返回:
            布尔值，表示是否存在该层级地址
        """
        return key in self.address_map

    def get_address(self, level=None, as_list=True):
        """
        获取格子的地址信息
        
        参数:
            level: 地址层级，如果为None则获取最后一级
            as_list: 是否返回列表形式，False则返回字符串
        返回:
            地址列表或地址字符串
        """
        # 如果未指定层级，则使用最后一级
        level = level or self.address_keys[-1]
        # 确保指定的层级存在于地址关键字列表中
        assert level in self.address_keys, "Can not find {} from {}".format(
            level, self.address_keys
        )
        # 获取层级位置
        pos = self.address_keys.index(level) + 1
        
        # 根据需要返回列表或字符串
        if as_list:
            return self.address[:pos]
        return ":".join(self.address[:pos])

    def get_addresses(self):
        """
        获取格子的所有层级地址字符串
        
        返回:
            地址字符串列表，从第二级开始
        """
        addresses = []
        if len(self.address) > 1:
            addresses = [
                ":".join(self.address[:i]) for i in range(2, len(self.address) + 1)
            ]
        return addresses

    @property
    def events(self):
        """
        事件列表属性
        
        返回:
            格子上的事件字典
        """
        return self._events

    @property
    def is_empty(self):
        """
        判断格子是否为空
        
        返回:
            布尔值，如果格子只有世界层级且无事件则为True
        """
        return len(self.address) == 1 and not self._events


class Maze:
    """
    迷宫/地图类，管理整个虚拟环境的空间结构
    包括格子管理、路径查找和空间关系处理
    """
    def __init__(self, config, logger):
        """
        初始化地图系统
        
        参数:
            config: 地图配置字典，包含大小、格子地址等信息
            logger: 日志记录器
        """
        # 定义地图基本属性
        self.maze_height, self.maze_width = config["size"]  # 地图尺寸
        self.tile_size = config["tile_size"]  # 格子大小
        address_keys = config["tile_address_keys"]  # 地址层级关键字
        
        # 初始化地图格子二维数组，默认全部为空格子
        self.tiles = [
            [
                Tile((x, y), config["world"], address_keys)
                for x in range(self.maze_width)
            ]
            for y in range(self.maze_height)
        ]
        
        # 根据配置更新特定格子的信息
        for tile in config["tiles"]:
            x, y = tile.pop("coord")  # 获取坐标并从配置中移除
            self.tiles[y][x] = Tile((x, y), config["world"], address_keys, **tile)  # 创建带地址的格子

        # 构建地址到格子坐标的映射字典，用于快速查找
        self.address_tiles = dict()
        for i in range(self.maze_height):
            for j in range(self.maze_width):
                for add in self.tile_at([j, i]).get_addresses():
                    self.address_tiles.setdefault(add, set()).add((j, i))

        self.logger = logger  # 保存日志记录器

    # def find_path(self, src_coord, dst_coord):
    #     """
    #     使用广度优先搜索算法找到从源坐标到目标坐标的路径
    #
    #     参数:
    #         src_coord: 起始坐标 (x, y)
    #         dst_coord: 目标坐标 (x, y)
    #     返回:
    #         坐标列表，表示从起点到终点的路径
    #     """
    #     # 初始化距离地图，用于BFS算法
    #     map = [[0 for _ in range(self.maze_width)] for _ in range(self.maze_height)]
    #     # 初始化边界队列和已访问集合
    #     frontier, visited = [src_coord], set()
    #     # 设置起点距离为1
    #     map[src_coord[1]][src_coord[0]] = 1
    #
    #     # 广度优先搜索直到找到目标点
    #     while map[dst_coord[1]][dst_coord[0]] == 0:
    #         new_frontier = []
    #         for f in frontier:
    #             # 检查当前点周围的所有点
    #             for c in self.get_around(f):
    #                 # 确保坐标在地图范围内、未被访问过、未标记距离
    #                 if (
    #                     0 < c[0] < self.maze_width - 1
    #                     and 0 < c[1] < self.maze_height - 1
    #                     and map[c[1]][c[0]] == 0
    #                     and c not in visited
    #                 ):
    #                     # 标记距离为当前点距离+1
    #                     map[c[1]][c[0]] = map[f[1]][f[0]] + 1
    #                     # 添加到下一轮边界队列
    #                     new_frontier.append(c)
    #                     # 标记为已访问
    #                     visited.add(c)
    #         # 更新边界队列
    #         frontier = new_frontier
    #
    #     # 从终点回溯构建路径
    #     step = map[dst_coord[1]][dst_coord[0]]
    #     path = [dst_coord]
    #     while step > 1:
    #         # 寻找距离比当前点小1的相邻点
    #         for c in self.get_around(path[-1]):
    #             if map[c[1]][c[0]] == step - 1:
    #                 path.append(c)
    #                 break
    #         step -= 1
    #
    #     # 反转路径并返回（从起点到终点）
    #     return path[::-1]
    def find_path(self, src_coord, dst_coord):
        """
        使用广度优先搜索算法找到从源坐标到目标坐标的路径（限制 frontier 坐标范围）

        参数:
            src_coord: 起始坐标 (x, y)
            dst_coord: 目标坐标 (x, y)
        返回:
            坐标列表，表示从起点到终点的路径；若无法到达，则返回空列表
        """
        # 检查目标格是否为碰撞格
        if self.tile_at(dst_coord).collision:
            self.logger.warning(f"目标格子 {dst_coord} 为碰撞格，无法到达。")
            return []

        width, height = self.maze_width, self.maze_height
        map = [[0 for _ in range(width)] for _ in range(height)]

        src_coord = tuple(src_coord)
        dst_coord = tuple(dst_coord)
        visited = set([src_coord])
        frontier = [src_coord]
        map[src_coord[1]][src_coord[0]] = 1

        max_steps = width * height
        steps = 0

        while map[dst_coord[1]][dst_coord[0]] == 0:
            if not frontier or steps > max_steps:
                self.logger.warning(f"无法从 {src_coord} 到达 {dst_coord}，路径搜索失败。")
                return []

            new_frontier = []
            for f in frontier:
                for c in self.get_around(f):
                    x, y = c
                    c = tuple(c)  # 确保为 hashable 类型
                    if (
                            0 <= x < width and 0 <= y < height and
                            x <= 100 and y <= 140 and  # 限制条件
                            not self.tile_at(c).collision and
                            map[y][x] == 0 and
                            c not in visited
                    ):
                        map[y][x] = map[f[1]][f[0]] + 1
                        visited.add(c)
                        new_frontier.append(c)

            frontier = new_frontier
            steps += 1

        # 回溯路径
        path = [dst_coord]
        step = map[dst_coord[1]][dst_coord[0]]
        while step > 1:
            for c in self.get_around(path[-1]):
                x, y = c
                c = tuple(c)
                if 0 <= x < width and 0 <= y < height and map[y][x] == step - 1:
                    path.append(c)
                    break
            step -= 1

        return path[::-1]  # 从起点到终点

    def tile_at(self, coord):
        """
        获取指定坐标的格子对象
        
        参数:
            coord: 格子坐标 (x, y)
        返回:
            Tile对象
        """
        return self.tiles[coord[1]][coord[0]]

    def update_obj(self, coord, obj_event):
        """
        更新指定坐标处对象的事件状态
        
        参数:
            coord: 格子坐标 (x, y)
            obj_event: 对象事件
        """
        # 获取坐标处的格子
        tile = self.tile_at(coord)
        # 如果格子没有游戏对象层级，则跳过
        if not tile.has_address("game_object"):
            return
        # 如果事件地址与格子地址不匹配，则跳过
        if obj_event.address != tile.get_address("game_object"):
            return
            
        # 获取地址字符串
        addr = ":".join(obj_event.address)
        # 如果地址不在映射中，则跳过
        if addr not in self.address_tiles:
            return
            
        # 更新所有具有相同地址的格子上的事件
        for c in self.address_tiles[addr]:
            self.tile_at(c).update_events(obj_event)

    def get_scope(self, coord, config):
        """
        获取指定坐标周围的感知范围
        
        参数:
            coord: 中心坐标 (x, y)
            config: 感知配置，包含模式和范围
        返回:
            范围内的Tile对象列表
        """
        coords = []
        vision_r = config["vision_r"]  # 视野范围
        
        # 根据不同模式计算范围内的坐标
        if config["mode"] == "box":
            # 计算矩形范围的边界，确保在地图范围内
            x_range = [
                max(coord[0] - vision_r, 0),
                min(coord[0] + vision_r + 1, self.maze_width),
            ]
            y_range = [
                max(coord[1] - vision_r, 0),
                min(coord[1] + vision_r + 1, self.maze_height),
            ]
            # 生成范围内所有坐标的笛卡尔积
            coords = list(product(list(range(*x_range)), list(range(*y_range))))
            
        # 返回范围内所有格子对象
        return [self.tile_at(c) for c in coords]

    def get_around(self, coord, no_collision=True):
        """
        获取指定坐标周围的相邻格子坐标
        
        参数:
            coord: 中心坐标 (x, y)
            no_collision: 是否排除碰撞格子
        返回:
            相邻格子坐标列表
        """
        # 获取上下左右四个相邻坐标
        coords = [
            (coord[0] - 1, coord[1]),  # 左
            (coord[0] + 1, coord[1]),  # 右
            (coord[0], coord[1] - 1),  # 上
            (coord[0], coord[1] + 1),  # 下
        ]

        max_x = self.maze_width
        max_y = self.maze_height

        coords = [
            c for c in coords
            if 0 <= c[0] < max_x and 0 <= c[1] < max_y and (not no_collision or not self.tile_at(c).collision)
        ]
            
        return coords

    def get_address_tiles(self, address):
        """
        根据地址获取所有匹配的格子坐标
        
        参数:
            address: 地址列表或字符串
        返回:
            匹配地址的格子坐标集合
        """
        # 将地址转换为字符串形式
        addr = ":".join(address)
        
        # 如果地址存在于映射中，返回对应的格子集合
        if addr in self.address_tiles:
            return self.address_tiles[addr]
            
        # 如果找不到匹配地址，随机返回一个地址的格子集合
        return random.choice(list(self.address_tiles.values()))
