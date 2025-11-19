"""generative_agents.memory.spatial"""

import random

from modules import utils


class Spatial:
    """空间记忆类
    
    管理智能体对虚拟世界空间的认知，包括地址树结构和特殊地点的记忆。
    """
    
    def __init__(self, tree, address=None):
        """初始化空间记忆实例
        
        Args:
            tree: 空间层次结构的树形字典
            address: 预定义的特殊地址映射，如果为None则初始化为空字典
        """
        self.tree = tree
        self.address = address or {}
        if "sleeping" not in self.address and "睡觉" not in self.address and "living_area" in self.address:
            # self.address["sleeping"] = self.address["living_area"] + ["bed"]
            self.address["睡觉"] = self.address["living_area"] + ["床"]  # 将睡觉地点设为卧室的床

    def __str__(self):
        """返回空间记忆的字符串表示
        
        Returns:
            格式化后的空间层次结构树
        """
        return utils.dump_dict(self.tree)

    def add_leaf(self, address):
        """向空间树中添加新的叶节点
        
        Args:
            address: 要添加的地址，按层次结构排列的列表
        """
        def _add_leaf(left_address, tree):
            """递归添加叶节点的辅助函数
            
            Args:
                left_address: 剩余的地址路径
                tree: 当前处理的树节点
            """
            if len(left_address) == 2:
                leaves = tree.setdefault(left_address[0], [])
                if left_address[1] not in leaves:
                    leaves.append(left_address[1])
            elif len(left_address) > 2:
                _add_leaf(left_address[1:], tree.setdefault(left_address[0], {}))

        _add_leaf(address, self.tree)

    def find_address(self, hint, as_list=True):
        """根据提示查找匹配的地址
        
        Args:
            hint: 地址提示字符串
            as_list: 是否以列表形式返回地址，如果为False则返回字符串
            
        Returns:
            匹配的地址，根据as_list参数决定返回列表或字符串
        """
        address = []
        for key, path in self.address.items():
            if key in hint:
                address = path
                break
        if as_list:
            return address
        return ":".join(address)

    def get_leaves(self, address):
        """获取指定地址节点下的所有叶节点
        
        Args:
            address: 目标地址的路径列表
            
        Returns:
            地址节点下的所有叶节点列表
        """
        def _get_tree(address, tree):
            """递归获取叶节点的辅助函数
            
            Args:
                address: 剩余的地址路径
                tree: 当前处理的树节点
                
            Returns:
                目标节点下的所有叶节点
            """
            if not address:
                if isinstance(tree, dict):
                    return list(tree.keys())
                return tree
            if address[0] not in tree:
                return []
            return _get_tree(address[1:], tree[address[0]])

        return _get_tree(address, self.tree)

    def random_address(self):
        """生成一个随机的有效地址
        
        随机选择空间树中的路径，生成一个完整的地址
        
        Returns:
            随机生成的地址路径列表
        """
        address, tree = [], self.tree
        while isinstance(tree, dict):
            roots = [r for r in tree if len(tree[r]) > 0]
            address.append(random.choice(roots))
            tree = tree[address[-1]]
        address.append(random.choice(tree))
        return address
