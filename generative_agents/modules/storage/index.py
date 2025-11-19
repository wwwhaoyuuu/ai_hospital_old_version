"""generative_agents.storage.index
提供基于LlamaIndex的向量存储和检索功能，用于智能体的记忆系统
"""

import os
import time
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core.indices.vector_store.retrievers import VectorIndexRetriever
from llama_index.core.schema import TextNode
from llama_index import core as index_core
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core import Settings
from modules import utils


class LlamaIndex:
    """
    LlamaIndex包装类，提供向量索引和检索功能
    
    使用LlamaIndex库实现基于语义的文本存储和检索，支持不同类型的嵌入模型
    """
    def __init__(self, embedding, path=None):
        """
        初始化LlamaIndex实例
        
        Args:
            embedding: 嵌入模型配置字典，包含类型和模型名称
            path: 索引存储路径，如果存在则加载已有索引
        """
        self._config = {"max_nodes": 0}  # 配置字典，记录最大节点数
        # 根据配置选择嵌入模型
        if embedding["type"] == "hugging_face":
            # 使用HuggingFace嵌入模型
            embed_model = HuggingFaceEmbedding(model_name=embedding["model"])
        elif embedding["type"] == "ollama":
            # 使用Ollama本地嵌入模型
            embed_model = OllamaEmbedding(
                model_name=embedding["model"],
                base_url=embedding["base_url"],
                ollama_additional_kwargs={"mirostat": 0},
            )
        else:
            # 不支持的嵌入模型类型
            raise NotImplementedError(
                "embedding type {} is not supported".format(embedding["type"])
            )

        # 配置LlamaIndex全局设置
        Settings.embed_model = embed_model  # 设置嵌入模型
        Settings.node_parser = SentenceSplitter(chunk_size=512, chunk_overlap=64)  # 设置文本分割器
        Settings.num_output = 1024  # 设置输出长度
        Settings.context_window = 4096  # 设置上下文窗口大小
        
        # 如果提供了路径且存在，则加载已有索引
        if path and os.path.exists(path):
            self._index = index_core.load_index_from_storage(
                index_core.StorageContext.from_defaults(persist_dir=path),
                show_progress=True,
            )
            self._config = utils.load_dict(os.path.join(path, "index_config.json"))  # 加载配置
        else:
            # 否则创建新的向量存储索引
            self._index = index_core.VectorStoreIndex([], show_progress=True)
        self._path = path  # 保存索引路径

    def add_node(
        self,
        text,
        metadata=None,
        exclude_llm_keys=None,
        exclude_embedding_keys=None,
        id=None,
    ):
        """
        向索引中添加文本节点
        
        Args:
            text: 节点文本内容
            metadata: 元数据字典，包含节点的附加信息
            exclude_llm_keys: 排除LLM处理的元数据键列表
            exclude_embedding_keys: 排除嵌入计算的元数据键列表
            id: 节点ID，如不提供则自动生成
            
        Returns:
            添加的TextNode实例
        """
        while True:
            try:
                # 初始化参数的默认值
                metadata = metadata or {}
                exclude_llm_keys = exclude_llm_keys or list(metadata.keys())
                exclude_embedding_keys = exclude_embedding_keys or list(metadata.keys())
                # 自动生成节点ID（如未提供）
                id = id or "node_" + str(self._config["max_nodes"])
                self._config["max_nodes"] += 1
                # 创建文本节点
                node = TextNode(
                    text=text,
                    id_=id,
                    metadata=metadata,
                    excluded_llm_metadata_keys=exclude_llm_keys,
                    excluded_embed_metadata_keys=exclude_embedding_keys,
                )
                # 插入节点到索引
                self._index.insert_nodes([node])
                return node
            except Exception as e:
                # 出错时打印错误并重试
                print(f"LlamaIndex.add_node() caused an error: {e}")
                time.sleep(5)

    def has_node(self, node_id):
        """
        检查索引中是否存在指定ID的节点
        
        Args:
            node_id: 要检查的节点ID
            
        Returns:
            布尔值，表示节点是否存在
        """
        return node_id in self._index.docstore.docs

    def find_node(self, node_id):
        """
        根据ID查找节点
        
        Args:
            node_id: 要查找的节点ID
            
        Returns:
            找到的TextNode实例
            
        Raises:
            KeyError: 如果节点不存在
        """
        return self._index.docstore.docs[node_id]

    def get_nodes(self, filter=None):
        """
        获取所有节点，可选择使用过滤函数
        
        Args:
            filter: 过滤函数，接受节点为参数并返回布尔值
            
        Returns:
            符合条件的节点列表
        """
        def _check(node):
            # 内部检查函数，如果没有提供过滤函数则返回True
            if not filter:
                return True
            return filter(node)

        # 返回所有通过检查的节点
        return [n for n in self._index.docstore.docs.values() if _check(n)]

    def remove_nodes(self, node_ids, delete_from_docstore=True):
        """
        从索引中删除指定ID的节点
        
        Args:
            node_ids: 要删除的节点ID列表
            delete_from_docstore: 是否从文档存储中删除，默认为True
        """
        self._index.delete_nodes(node_ids, delete_from_docstore=delete_from_docstore)

    def cleanup(self):
        """
        清理过期节点
        
        检查所有节点的创建和过期时间，删除那些已经过期或创建时间异常的节点
        
        Returns:
            被删除的节点ID列表
        """
        now, remove_ids = utils.get_timer().get_date(), []
        for node_id, node in self._index.docstore.docs.items():
            # 获取节点的创建时间和过期时间
            create = utils.to_date(node.metadata["create"])
            expire = utils.to_date(node.metadata["expire"])
            # 如果创建时间在当前时间之后或过期时间在当前时间之前，则标记为删除
            if create > now or expire < now:
                remove_ids.append(node_id)
        # 执行删除操作
        self.remove_nodes(remove_ids)
        return remove_ids

    def retrieve(
        self,
        text,
        similarity_top_k=5,
        filters=None,
        node_ids=None,
        retriever_creator=None,
    ):
        """
        根据文本检索相似节点
        
        Args:
            text: 查询文本
            similarity_top_k: 返回的最相似节点数量
            filters: 过滤条件字典
            node_ids: 限制检索范围的节点ID列表
            retriever_creator: 自定义检索器创建函数
            
        Returns:
            检索结果对象列表
        """
        while True:
            try:
                # 如果没有提供检索器创建函数，使用默认的VectorIndexRetriever
                retriever_creator = retriever_creator or VectorIndexRetriever
                return retriever_creator(
                    self._index,
                    similarity_top_k=similarity_top_k,
                    filters=filters,
                    node_ids=node_ids,
                ).retrieve(text)
            except Exception as e:
                # 出错时打印错误并重试
                print(f"LlamaIndex.retrieve() caused an error: {e}")
                time.sleep(5)

    def query(
        self,
        text,
        similarity_top_k=5,
        text_qa_template=None,
        refine_template=None,
        filters=None,
        query_creator=None,
    ):
        """
        执行文本查询，返回合成的查询结果
        
        Args:
            text: 查询文本
            similarity_top_k: 使用的最相似节点数量
            text_qa_template: 文本问答模板
            refine_template: 结果优化模板
            filters: 过滤条件字典
            query_creator: 自定义查询引擎创建函数
            
        Returns:
            查询结果对象
        """
        kwargs = {
            "similarity_top_k": similarity_top_k,
            "text_qa_template": text_qa_template,
            "refine_template": refine_template,
            "filters": filters,
        }
        while True:
            try:
                # 根据是否提供查询引擎创建函数，选择创建方式
                if query_creator:
                    query_engine = query_creator(retriever=self._index.as_retriever(**kwargs))
                else:
                    query_engine = self._index.as_query_engine(**kwargs)
                # 执行查询
                return query_engine.query(text)
            except Exception as e:
                # 出错时打印错误并重试
                print(f"LlamaIndex.query() caused an error: {e}")
                time.sleep(5)

    def save(self, path=None):
        """
        保存索引到磁盘
        
        Args:
            path: 保存路径，如不提供则使用初始化时的路径
        """
        path = path or self._path
        # 持久化索引数据
        self._index.storage_context.persist(path)
        # 保存配置信息
        utils.save_dict(self._config, os.path.join(path, "index_config.json"))

    @property
    def nodes_num(self):
        """
        获取索引中的节点数量
        
        Returns:
            整数，表示当前索引中的节点总数
        """
        return len(self._index.docstore.docs)
