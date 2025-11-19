"""generative_agents.memory.associate"""

import datetime
from llama_index.core.retrievers import BaseRetriever
from llama_index.core.vector_stores import MetadataFilters, ExactMatchFilter
from llama_index.core.indices.vector_store.retrievers import VectorIndexRetriever

from modules.storage.index import LlamaIndex
from modules import utils
from .event import Event


class Concept:
    """概念类
    
    表示智能体记忆中的概念（事件、想法或对话），包含元数据和有效期。
    """
    
    def __init__(
        self,
        describe,      # 概念描述
        node_id,       # 节点ID
        node_type,     # 节点类型（事件、想法或对话）
        subject,       # 主体
        predicate,     # 谓语
        object,        # 客体
        address,       # 地址
        poignancy,     # 情感强度（重要性）
        create=None,   # 创建时间
        expire=None,   # 过期时间
        access=None,   # 最后访问时间
    ):
        """初始化概念实例
        
        Args:
            describe: 概念的描述文本
            node_id: 概念在索引中的唯一标识
            node_type: 概念类型（event、thought或chat）
            subject: 概念的主体
            predicate: 概念的谓语
            object: 概念的客体
            address: 概念发生的地址（冒号分隔的字符串）
            poignancy: 概念的情感强度（影响其重要性）
            create: 概念的创建时间，默认为当前时间
            expire: 概念的过期时间，默认为创建时间后30天
            access: 概念的最后访问时间，默认为创建时间
        """
        self.node_id = node_id
        self.node_type = node_type
        self.event = Event(
            subject, predicate, object, describe=describe, address=address.split(":")
        )
        self.poignancy = poignancy
        self.create = utils.to_date(create) if create else utils.get_timer().get_date()
        if expire:
            self.expire = utils.to_date(expire)
        else:
            self.expire = self.create + datetime.timedelta(days=30)
        self.access = utils.to_date(access) if access else self.create

    def abstract(self):
        """生成概念的摘要信息
        
        Returns:
            包含概念类型、情感强度和时间信息的字典
        """
        return {
            "{}(P.{})".format(self.node_type, self.poignancy): str(self.event),
            "duration": "{} ~ {} (access: {})".format(
                self.create.strftime("%Y%m%d-%H:%M"),
                self.expire.strftime("%Y%m%d-%H:%M"),
                self.access.strftime("%Y%m%d-%H:%M"),
            ),
        }

    def __str__(self):
        """返回概念的字符串表示
        
        Returns:
            格式化后的概念摘要信息
        """
        return utils.dump_dict(self.abstract())

    @property
    def describe(self):
        """获取概念的描述文本
        
        Returns:
            概念的描述文本
        """
        return self.event.get_describe()

    @classmethod
    def from_node(cls, node):
        """从索引节点创建概念实例
        
        Args:
            node: 索引中的节点对象
            
        Returns:
            新创建的Concept实例
        """
        return cls(node.text, node.id_, **node.metadata)

    @classmethod
    def from_event(cls, node_id, node_type, event, poignancy):
        """从事件创建概念实例
        
        Args:
            node_id: 节点ID
            node_type: 节点类型
            event: 事件对象
            poignancy: 情感强度
            
        Returns:
            新创建的Concept实例
        """
        return cls(
            event.get_describe(),
            node_id,
            node_type,
            event.subject,
            event.predicate,
            event.object,
            ":".join(event.address),
            poignancy,
        )


class AssociateRetriever(BaseRetriever):
    """关联检索器类
    
    自定义检索器，扩展了LlamaIndex的检索功能，添加了基于近期度、相关性和重要性的重排序。
    """
    
    def __init__(self, config, *args, **kwargs) -> None:
        """初始化关联检索器
        
        Args:
            config: 检索配置字典，包含近期度衰减、权重等参数
            *args, **kwargs: 传递给VectorIndexRetriever的参数
        """
        self._config = config
        self._vector_retriever = VectorIndexRetriever(*args, **kwargs)
        super().__init__()

    def _retrieve(self, query_bundle):
        """根据查询检索节点
        
        综合考虑近期度、相关性和重要性，对检索结果进行重新排序
        
        Args:
            query_bundle: 查询包
            
        Returns:
            排序后的节点列表
        """
        nodes = self._vector_retriever.retrieve(query_bundle)
        if not nodes:
            return []
        nodes = sorted(
            nodes, key=lambda n: utils.to_date(n.metadata["access"]), reverse=True
        )
        # get scores
        fac = self._config["recency_decay"]
        recency_scores = self._normalize(
            [fac**i for i in range(1, len(nodes) + 1)], self._config["recency_weight"]
        )
        relevance_scores = self._normalize(
            [n.score for n in nodes], self._config["relevance_weight"]
        )
        importance_scores = self._normalize(
            [n.metadata["poignancy"] for n in nodes], self._config["importance_weight"]
        )
        final_scores = {
            n.id_: r1 + r2 + i
            for n, r1, r2, i in zip(
                nodes, recency_scores, relevance_scores, importance_scores
            )
        }
        # re-rank nodes
        nodes = sorted(nodes, key=lambda n: final_scores[n.id_], reverse=True)
        nodes = nodes[: self._config["retrieve_max"]]
        for n in nodes:
            n.metadata["access"] = utils.get_timer().get_date("%Y%m%d-%H:%M:%S")
        return nodes

    def _normalize(self, data, factor=1, t_min=0, t_max=1):
        """将数据标准化到指定范围
        
        Args:
            data: 要标准化的数据列表
            factor: 缩放因子
            t_min: 目标范围的最小值
            t_max: 目标范围的最大值
            
        Returns:
            标准化后的数据列表
        """
        min_val, max_val = min(data), max(data)
        diff = max_val - min_val
        if diff == 0:
            return [(t_max - t_min) * factor / 2 for _ in data]
        return [(d - min_val) * (t_max - t_min) * factor / diff + t_min for d in data]


class Associate:
    """记忆关联系统
    
    管理智能体的长期记忆，包括事件、想法和对话的存储、检索和关联。
    """
    
    def __init__(
        self,
        path,             # 索引存储路径
        embedding,        # 嵌入模型名称
        retention=8,      # 每次检索返回的记忆数量
        max_memory=-1,    # 最大记忆数量，-1表示无限制
        max_importance=10, # 最大重要性得分
        recency_decay=0.995, # 近期度衰减因子
        recency_weight=0.5,  # 近期度权重
        relevance_weight=3,  # 相关性权重
        importance_weight=2, # 重要性权重
        memory=None,        # 预加载的记忆
    ):
        """初始化记忆关联系统
        
        Args:
            path: 索引存储路径
            embedding: 嵌入模型名称
            retention: 每次检索返回的记忆数量
            max_memory: 最大记忆数量，-1表示无限制
            max_importance: 最大重要性得分
            recency_decay: 近期度衰减因子
            recency_weight: 近期度权重
            relevance_weight: 相关性权重
            importance_weight: 重要性权重
            memory: 预加载的记忆，如果为None则初始化为空记忆
        """
        self._index_config = {"embedding": embedding, "path": path}
        self._index = LlamaIndex(**self._index_config)
        self.memory = memory or {"event": [], "thought": [], "chat": []}
        self.cleanup_index()
        self.retention = retention
        self.max_memory = max_memory
        self.max_importance = max_importance
        self._retrieve_config = {
            "recency_decay": recency_decay,
            "recency_weight": recency_weight,
            "relevance_weight": relevance_weight,
            "importance_weight": importance_weight,
        }

    def abstract(self):
        """生成记忆系统的摘要信息
        
        Returns:
            包含节点数量和各类型记忆描述的字典
        """
        des = {"nodes": self._index.nodes_num}
        for t in ["event", "chat", "thought"]:
            des[t] = [self.find_concept(c).describe for c in self.memory[t]]
        return des

    def __str__(self):
        """返回记忆系统的字符串表示
        
        Returns:
            格式化后的记忆系统摘要
        """
        return utils.dump_dict(self.abstract())

    def cleanup_index(self):
        """清理索引中的过期节点
        
        移除已过期的节点，并更新记忆列表
        """
        node_ids = self._index.cleanup()
        self.memory = {
            n_type: [n for n in nodes if n not in node_ids]
            for n_type, nodes in self.memory.items()
        }

    def add_node(
        self,
        node_type,   # 节点类型
        event,       # 事件对象
        poignancy,   # 情感强度
        create=None, # 创建时间
        expire=None, # 过期时间
        filling=None, # 填充信息
    ):
        """向记忆系统添加新节点
        
        Args:
            node_type: 节点类型（event、thought或chat）
            event: 事件对象
            poignancy: 情感强度
            create: 创建时间，默认为当前时间
            expire: 过期时间，默认为创建时间后30天
            filling: 填充信息，默认为None
            
        Returns:
            新添加的概念对象
        """
        create = create or utils.get_timer().get_date()
        expire = expire or (create + datetime.timedelta(days=30))
        metadata = {
            "node_type": node_type,
            "subject": event.subject,
            "predicate": event.predicate,
            "object": event.object,
            "address": ":".join(event.address),
            "poignancy": poignancy,
            "create": create.strftime("%Y%m%d-%H:%M:%S"),
            "expire": expire.strftime("%Y%m%d-%H:%M:%S"),
            "access": create.strftime("%Y%m%d-%H:%M:%S"),
        }
        node = self._index.add_node(event.get_describe(), metadata)
        memory = self.memory[node_type]
        memory.insert(0, node.id_)
        if len(memory) >= self.max_memory > 0:
            self._index.remove_nodes(memory[self.max_memory:])
            self.memory[node_type] = memory[: self.max_memory - 1]
        return self.to_concept(node)

    def to_concept(self, node):
        """将索引节点转换为概念对象
        
        Args:
            node: 索引节点
            
        Returns:
            转换后的概念对象
        """
        return Concept.from_node(node)

    def find_concept(self, node_id):
        """根据节点ID查找概念
        
        Args:
            node_id: 节点ID
            
        Returns:
            查找到的概念对象
        """
        return self.to_concept(self._index.find_node(node_id))

    def _retrieve_nodes(self, node_type, text=None):
        """检索指定类型的节点
        
        Args:
            node_type: 节点类型
            text: 检索文本，如果为None则返回所有该类型的节点
            
        Returns:
            检索到的概念对象列表
        """
        if text:
            filters = MetadataFilters(
                filters=[ExactMatchFilter(key="node_type", value=node_type)]
            )
            nodes = self._index.retrieve(
                text, filters=filters, node_ids=self.memory[node_type]
            )
        else:
            nodes = [self._index.find_node(n) for n in self.memory[node_type]]
        return [self.to_concept(n) for n in nodes[: self.retention]]

    def retrieve_events(self, text=None):
        """检索事件类型的节点
        
        Args:
            text: 检索文本，如果为None则返回所有事件节点
            
        Returns:
            检索到的事件概念列表
        """
        return self._retrieve_nodes("event", text)

    def retrieve_thoughts(self, text=None):
        """检索想法类型的节点
        
        Args:
            text: 检索文本，如果为None则返回所有想法节点
            
        Returns:
            检索到的想法概念列表
        """
        return self._retrieve_nodes("thought", text)

    def retrieve_chats(self, name=None):
        """检索对话类型的节点
        
        Args:
            name: 对话参与者名称，用于构建检索文本
            
        Returns:
            检索到的对话概念列表
        """
        text = ("对话 " + name) if name else None
        return self._retrieve_nodes("chat", text)

    def retrieve_focus(self, focus, retrieve_max=30, reduce_all=True):
        """检索与关注点相关的节点
        
        Args:
            focus: 关注点列表
            retrieve_max: 每个关注点最多检索的节点数量
            reduce_all: 是否将结果合并到一个列表中
            
        Returns:
            检索到的概念对象列表或字典（取决于reduce_all参数）
        """
        def _create_retriever(*args, **kwargs):
            """创建关联检索器的辅助函数
            
            Args:
                *args, **kwargs: 传递给AssociateRetriever的参数
                
            Returns:
                新创建的AssociateRetriever实例
            """
            self._retrieve_config["retrieve_max"] = retrieve_max
            return AssociateRetriever(self._retrieve_config, *args, **kwargs)

        retrieved = {}
        node_ids = self.memory["event"] + self.memory["thought"]
        for text in focus:
            nodes = self._index.retrieve(
                text,
                similarity_top_k=len(node_ids),
                node_ids=node_ids,
                retriever_creator=_create_retriever,
            )
            if reduce_all:
                retrieved.update({n.id_: n for n in nodes})
            else:
                retrieved[text] = nodes
        if reduce_all:
            return [self.to_concept(v) for v in retrieved.values()]
        return {
            text: [self.to_concept(n) for n in nodes]
            for text, nodes, in retrieved.items()
        }

    def get_relation(self, node):
        """获取与给定节点相关的其他节点
        
        Args:
            node: 概念节点
            
        Returns:
            包含原始节点、相关事件和相关想法的字典
        """
        return {
            "node": node,
            "events": self.retrieve_events(node.describe),
            "thoughts": self.retrieve_thoughts(node.describe),
        }

    def to_dict(self):
        """将记忆系统转换为字典格式，用于序列化
        
        保存索引并返回记忆字典
        
        Returns:
            包含记忆信息的字典
        """
        self._index.save()
        return {"memory": self.memory}

    @property
    def index(self):
        """获取底层的LlamaIndex索引
        
        Returns:
            LlamaIndex实例
        """
        return self._index
