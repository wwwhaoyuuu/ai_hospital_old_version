"""generative_agents.model.llm_model

本模块实现了与各种大语言模型接口的集成，支持OpenAI、Ollama、ZhipuAI、百度千帆和讯飞星火等多种模型接口。
主要功能包括模型的初始化、向量嵌入生成和文本补全。
"""

import os
import time
import re
import json
import requests

from modules.utils.namespace import ModelType
from modules import utils


class ModelStyle:
    """模型样式常量类
    
    定义了支持的各种模型接口的标识符
    """

    OPEN_AI = "openai"     # OpenAI API接口
    QIANFAN = "qianfan"    # 百度千帆API接口
    SPARK_AI = "sparkai"   # 讯飞星火API接口
    ZHIPU_AI = "zhipuai"   # 智谱AI API接口
    OLLAMA = "ollama"      # Ollama本地API接口


class LLMModel:
    """大语言模型基类
    
    所有具体模型实现的抽象基类，定义了通用接口和功能
    """
    
    def __init__(self, base_url, model, embedding_model, keys, config=None):
        """初始化大语言模型实例
        
        Args:
            base_url: API基础URL
            model: 使用的模型名称
            embedding_model: 用于生成嵌入向量的模型名称
            keys: API密钥字典
            config: 额外配置参数字典
        """
        self._base_url = base_url
        self._model = model
        self._embedding_model = embedding_model
        self._handle = self.setup(keys, config)  # 初始化模型特定的客户端或参数
        self._meta_responses = []  # 存储原始模型响应
        self._summary = {"total": [0, 0, 0]}  # 请求统计信息 [总请求数, 成功数, 失败数]
        self._enabled = True  # 模型是否可用标志

    def embedding(self, text, retry=10):
        """生成文本嵌入向量，支持重试
        
        Args:
            text: 输入文本
            retry: 最大重试次数
            
        Returns:
            文本的嵌入向量，失败返回None
        """
        response = None
        for _ in range(retry):
            try:
                response = self._embedding(text)
            except Exception as e:
                print(f"LLMModel.embedding() caused an error: {e}")
                time.sleep(5)  # 出错后等待5秒再重试
                continue
            if response:
                break
        return response

    def _embedding(self, text):
        """生成文本嵌入向量的具体实现
        
        需要由子类实现的抽象方法
        
        Args:
            text: 输入文本
            
        Raises:
            NotImplementedError: 子类必须实现此方法
        """
        raise NotImplementedError(
            "_embedding is not support for " + str(self.__class__)
        )

    def completion(
        self,
        prompt,
        retry=10,
        callback=None,
        failsafe=None,
        caller="llm_normal",
        **kwargs
    ):
        """执行文本补全，支持重试和回调处理
        
        Args:
            prompt: 提示语文本
            retry: 最大重试次数
            callback: 处理模型响应的回调函数
            failsafe: 失败时的默认返回值
            caller: 调用者标识，用于统计
            **kwargs: 传递给具体模型的额外参数
            
        Returns:
            处理后的模型响应或failsafe值（如果处理失败）
        """
        response, self._meta_responses = None, []
        self._summary.setdefault(caller, [0, 0, 0])  # 确保调用者的统计项存在
        for _ in range(retry):
            try:
                meta_response = self._completion(prompt, **kwargs)  # 调用子类实现的方法
                self._meta_responses.append(meta_response)
                self._summary["total"][0] += 1  # 总请求数+1
                self._summary[caller][0] += 1   # 该调用者请求数+1
                if callback:
                    response = callback(meta_response)  # 应用回调函数处理响应
                else:
                    response = meta_response
            except Exception as e:
                print(f"LLMModel.completion() caused an error: {e}")
                time.sleep(5)  # 出错后等待5秒再重试
                response = None
                continue
            if response is not None:
                break
        # 更新统计信息
        pos = 2 if response is None else 1  # 1-成功，2-失败
        self._summary["total"][pos] += 1
        self._summary[caller][pos] += 1
        return response or failsafe  # 如果响应为None，则返回failsafe值

    def _completion(self, prompt, **kwargs):
        """执行文本补全的具体实现
        
        需要由子类实现的抽象方法
        
        Args:
            prompt: 提示语文本
            **kwargs: 额外参数
            
        Raises:
            NotImplementedError: 子类必须实现此方法
        """
        raise NotImplementedError(
            "_completion is not support for " + str(self.__class__)
        )

    def is_available(self):
        """检查模型是否可用
        
        Returns:
            布尔值，表示模型是否可用
        """
        return self._enabled  # and self._summary["total"][2] <= 10

    def get_summary(self):
        """获取模型调用统计摘要
        
        Returns:
            包含模型名称和请求统计的字典
        """
        des = {}
        for k, v in self._summary.items():
            des[k] = "S:{},F:{}/R:{}".format(v[1], v[2], v[0])  # 成功数,失败数/总请求数
        return {"model": self._model, "summary": des}

    def disable(self):
        """禁用此模型实例
        
        将模型标记为不可用
        """
        self._enabled = False

    @property
    def meta_responses(self):
        """获取原始模型响应列表
        
        Returns:
            存储的原始响应列表
        """
        return self._meta_responses

    @classmethod
    def model_type(cls):
        """获取模型类型
        
        Returns:
            表示LLM模型类型的常量
        """
        return ModelType.LLM


@utils.register_model
class OpenAILLMModel(LLMModel):
    """OpenAI模型接口实现
    
    支持GPT系列模型和OpenAI嵌入模型
    """
    
    def setup(self, keys, config):
        """初始化OpenAI客户端
        
        Args:
            keys: 包含API密钥的字典
            config: 配置参数
            
        Returns:
            OpenAI客户端实例
        """
        from openai import OpenAI

        self._embedding_model = config.get("embedding_model", "text-embedding-3-small")
        return OpenAI(api_key=keys["OPENAI_API_KEY"])

    def _embedding(self, text):
        """使用OpenAI生成文本嵌入向量
        
        Args:
            text: 输入文本
            
        Returns:
            嵌入向量
        """
        response = self._handle.embeddings.create(
            input=text, model=self._embedding_model
        )
        return response.data[0].embedding

    def _completion(self, prompt, temperature=0.00001):
        """使用OpenAI执行文本补全
        
        Args:
            prompt: 提示语文本
            temperature: 温度参数，控制输出随机性
            
        Returns:
            模型生成的文本
        """
        messages = [{"role": "user", "content": prompt}]
        response = self._handle.chat.completions.create(
            model=self._model, messages=messages, temperature=temperature
        )
        if len(response.choices) > 0:
            return response.choices[0].message.content
        return ""

    @classmethod
    def support_model(cls, model):
        """检查是否支持指定的模型
        
        Args:
            model: 模型名称
            
        Returns:
            布尔值，表示是否支持该模型
        """
        return model in ("gpt-3.5-turbo", "text-embedding-3-small")

    @classmethod
    def creatable(cls, keys, config):
        """检查是否可以创建此模型实例
        
        Args:
            keys: API密钥字典
            config: 配置参数
            
        Returns:
            布尔值，表示是否可以创建
        """
        return "OPENAI_API_KEY" in keys

    @classmethod
    def model_style(cls):
        """获取模型样式
        
        Returns:
            表示模型接口类型的常量
        """
        return ModelStyle.OPEN_AI


@utils.register_model
class OllamaLLMModel(LLMModel):
    """Ollama模型接口实现
    
    支持通过Ollama本地API调用开源模型
    """
    
    def setup(self, keys, config):
        """初始化Ollama客户端
        
        Args:
            keys: 包含API密钥的字典（Ollama不需要密钥）
            config: 配置参数
            
        Returns:
            None，因为Ollama使用直接的API调用
        """
        return None

    def ollama_chat(self, messages, temperature, stream):
        """调用Ollama聊天接口
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            stream: 是否使用流式输出
            
        Returns:
            API响应的JSON结果
        """
        headers = {
            "Content-Type": "application/json"
        }
        params = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }

        response = requests.post(
            url=f"{self._base_url}/chat/completions",
            headers=headers,
            json=params,
            stream=stream
        )
        return response.json()

    def ollama_embeddings(self, text):
        """调用Ollama嵌入向量生成接口
        
        Args:
            text: 输入文本
            
        Returns:
            API响应的JSON结果
        """
        headers = {
            "Content-Type": "application/json"
        }
        params = {
            "model": self._embedding_model,
            "input": text,
        }

        response = requests.post(
            url=f"{self._base_url}/embeddings",
            headers=headers,
            json=params,
        )
        return response.json()

    def _embedding(self, text):
        """使用Ollama生成文本嵌入向量
        
        Args:
            text: 输入文本
            
        Returns:
            嵌入向量
        """
        response = self.ollama_embeddings(text)
        return response["data"][0]["embedding"]

    def _completion(self, prompt, temperature=0.00001):
        """使用Ollama执行文本补全
        
        Args:
            prompt: 提示语文本
            temperature: 温度参数
            
        Returns:
            模型生成的文本
        """
        messages = [{"role": "user", "content": prompt}]
        response = self.ollama_chat(messages=messages, temperature=temperature, stream=False)
        if response and len(response["choices"]) > 0:
            return response["choices"][0]["message"]["content"]
        return ""

    @classmethod
    def support_model(cls, model):
        """检查是否支持指定的模型
        
        Ollama支持任何已安装的模型
        
        Args:
            model: 模型名称
            
        Returns:
            总是返回True
        """
        return True

    @classmethod
    def creatable(cls, keys, config):
        """检查是否可以创建此模型实例
        
        Ollama不需要API密钥
        
        Args:
            keys: API密钥字典
            config: 配置参数
            
        Returns:
            总是返回True
        """
        return True

    @classmethod
    def model_style(cls):
        """获取模型样式
        
        Returns:
            表示Ollama模型接口的常量
        """
        return ModelStyle.OLLAMA


@utils.register_model
class ZhipuAILLMModel(LLMModel):
    """智谱AI模型接口实现
    
    支持智谱GLM系列模型
    """
    
    def setup(self, keys, config):
        """初始化智谱AI客户端
        
        Args:
            keys: 包含API密钥的字典
            config: 配置参数
            
        Returns:
            ZhipuAI客户端实例
        """
        from zhipuai import ZhipuAI

        return ZhipuAI(api_key=keys["ZHIPUAI_API_KEY"])

    def _embedding(self, text):
        """使用智谱AI生成文本嵌入向量
        
        Args:
            text: 输入文本
            
        Returns:
            嵌入向量
        """
        response = self._handle.embeddings.create(model="embedding-2", input=text)
        return response.data[0].embedding

    def _completion(self, prompt, temperature=0.00001):
        """使用智谱AI执行文本补全
        
        Args:
            prompt: 提示语文本
            temperature: 温度参数
            
        Returns:
            模型生成的文本
        """
        messages = [{"role": "user", "content": prompt}]
        response = self._handle.chat.completions.create(
            model=self._model, messages=messages, temperature=temperature
        )
        if len(response.choices) > 0:
            return response.choices[0].message.content
        return ""

    @classmethod
    def support_model(cls, model):
        """检查是否支持指定的模型
        
        Args:
            model: 模型名称
            
        Returns:
            布尔值，表示是否支持该模型
        """
        return model in ("glm-4")

    @classmethod
    def creatable(cls, keys, config):
        """检查是否可以创建此模型实例
        
        Args:
            keys: API密钥字典
            config: 配置参数
            
        Returns:
            布尔值，表示是否可以创建
        """
        return "ZHIPUAI_API_KEY" in keys

    @classmethod
    def model_style(cls):
        """获取模型样式
        
        Returns:
            表示智谱AI模型接口的常量
        """
        return ModelStyle.ZHIPU_AI


@utils.register_model
class QIANFANLLMModel(LLMModel):
    """百度千帆模型接口实现
    
    支持百度ERNIE系列模型和文心系列模型
    """
    
    def setup(self, keys, config):
        """初始化百度千帆客户端
        
        Args:
            keys: 包含API密钥的字典
            config: 配置参数
            
        Returns:
            包含千帆API密钥的字典
        """
        handle = {k: keys[k] for k in ["QIANFAN_AK", "QIANFAN_SK"]}
        for k, v in handle.items():
            os.environ[k] = v  # 设置环境变量，供qianfan库使用
        return handle

    def _embedding(self, text):
        """使用百度千帆生成文本嵌入向量
        
        通过直接调用API接口实现
        
        Args:
            text: 输入文本
            
        Returns:
            嵌入向量
        """
        # 获取访问令牌
        url = "https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={0}&client_secret={1}".format(
            self._handle["QIANFAN_AK"], self._handle["QIANFAN_SK"]
        )
        payload = json.dumps("")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        response = requests.request("POST", url, headers=headers, data=payload)
        # 调用embedding API
        url = (
            "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/embeddings/embedding-v1?access_token="
            + str(response.json().get("access_token"))
        )
        input = []
        input.append(text)
        payload = json.dumps({"input": input}, ensure_ascii=False)
        headers = {"Content-Type": "application/json"}
        # 发送请求
        response = requests.request("POST", url, headers=headers, data=payload)
        response = json.loads(response.text)
        return response["data"][0]["embedding"]

    def _completion(self, prompt, temperature=0.00001):
        """使用百度千帆执行文本补全
        
        Args:
            prompt: 提示语文本
            temperature: 温度参数
            
        Returns:
            模型生成的文本
        """
        import qianfan

        messages = [{"role": "user", "content": prompt}]
        resp = qianfan.ChatCompletion().do(
            messages=messages, model=self._model, temperature=temperature
        )
        return resp["result"]

    @classmethod
    def support_model(cls, model):
        """检查是否支持指定的模型
        
        Args:
            model: 模型名称
            
        Returns:
            布尔值，表示是否支持该模型
        """
        return model in ("ERNIE-Bot", "Yi-34B-Chat")

    @classmethod
    def creatable(cls, keys, config):
        """检查是否可以创建此模型实例
        
        Args:
            keys: API密钥字典
            config: 配置参数
            
        Returns:
            布尔值，表示是否可以创建
        """
        return "QIANFAN_AK" in keys and "QIANFAN_SK" in keys

    @classmethod
    def model_style(cls):
        """获取模型样式
        
        Returns:
            表示百度千帆模型接口的常量
        """
        return ModelStyle.QIANFAN


@utils.register_model
class SparkAILLMModel(LLMModel):
    """讯飞星火模型接口实现
    
    支持讯飞星火认知大模型的多个版本
    """
    
    def setup(self, keys, config):
        """初始化讯飞星火客户端配置
        
        Args:
            keys: 包含API密钥的字典
            config: 配置参数
            
        Returns:
            包含星火配置和密钥的字典
        """
        spark_url_tpl = "wss://spark-api.xf-yun.com/{}/chat"
        handle = {"params": {}, "keys": {}}
        # 根据模型版本设置对应的参数
        if self._model == "spark_v1.5":
            handle["params"] = {
                "domain": "general",  # 用于配置大模型版本
                "spark_url": spark_url_tpl.format("v1.1"),  # 云端环境的服务地址
            }
        elif self._model == "spark_v2.0":
            handle["params"] = {
                "domain": "generalv2",  # 用于配置大模型版本
                "spark_url": spark_url_tpl.format("v2.1"),  # 云端环境的服务地址
            }
        elif self._model == "spark_v3.0":
            handle["params"] = {
                "domain": "generalv3",  # 用于配置大模型版本
                "spark_url": spark_url_tpl.format("v3.1"),  # 云端环境的服务地址
            }
        elif self._model == "spark_v3.5":
            handle["params"] = {
                "domain": "generalv3.5",  # 用于配置大模型版本
                "spark_url": spark_url_tpl.format("v3.5"),  # 云端环境的服务地址
            }
        needed_keys = ["SPARK_APPID", "SPARK_API_SECRET", "SPARK_API_KEY"]
        handle["keys"] = {k: keys[k] for k in needed_keys}
        return handle

    def _completion(self, prompt, temperature=0.00001, streaming=False):
        """使用讯飞星火执行文本补全
        
        Args:
            prompt: 提示语文本
            temperature: 温度参数
            streaming: 是否使用流式输出
            
        Returns:
            模型生成的文本
        """
        from sparkai.llm.llm import ChatSparkLLM
        from sparkai.core.messages import ChatMessage

        spark_llm = ChatSparkLLM(
            spark_api_url=self._handle["params"]["spark_url"],
            spark_app_id=self._handle["keys"]["SPARK_APPID"],
            spark_api_key=self._handle["keys"]["SPARK_API_KEY"],
            spark_api_secret=self._handle["keys"]["SPARK_API_SECRET"],
            spark_llm_domain=self._handle["params"]["domain"],
            temperature=temperature,
            streaming=streaming,
        )
        messages = [ChatMessage(role="user", content=prompt)]
        resp = spark_llm.generate([messages])
        return resp

    @classmethod
    def support_model(cls, model):
        """检查是否支持指定的模型
        
        Args:
            model: 模型名称
            
        Returns:
            布尔值，表示是否支持该模型
        """
        return model in ("spark_v1.5", "spark_v2.1", "spark_v3.1", "spark_v3.5")

    @classmethod
    def creatable(cls, keys, config):
        """检查是否可以创建此模型实例
        
        Args:
            keys: API密钥字典
            config: 配置参数
            
        Returns:
            布尔值，表示是否可以创建
        """
        needed_keys = ["SPARK_APPID", "SPARK_API_SECRET", "SPARK_API_KEY"]
        return all(k in keys for k in needed_keys)

    @classmethod
    def model_style(cls):
        """获取模型样式
        
        Returns:
            表示讯飞星火模型接口的常量
        """
        return ModelStyle.SPARK_AI


def create_llm_model(base_url, model, embedding_model, keys, config=None):
    """创建大语言模型实例
    
    根据提供的模型名称和配置，创建适合的模型实例
    
    Args:
        base_url: API基础URL
        model: 模型名称
        embedding_model: 嵌入模型名称
        keys: API密钥字典
        config: 额外配置参数
        
    Returns:
        LLMModel实例，如果没有合适的模型则返回None
    """
    for _, model_cls in utils.get_registered_model(ModelType.LLM).items():
        if model_cls.support_model(model) and model_cls.creatable(keys, config):
            return model_cls(base_url, model, embedding_model, keys, config=config)
    return None


def parse_llm_output(response, patterns, mode="match_last", ignore_empty=False):
    """解析LLM输出，提取匹配的文本
    
    Args:
        response: LLM生成的响应文本
        patterns: 正则表达式模式或模式列表
        mode: 匹配模式，可选值："match_first"、"match_last"、"match_all"
        ignore_empty: 是否忽略空匹配结果
        
    Returns:
        根据mode参数返回匹配结果：
        - match_first: 第一个匹配结果
        - match_last: 最后一个匹配结果
        - match_all: 所有匹配结果列表
        
    Raises:
        AssertionError: 如果未找到匹配且ignore_empty为False
    """
    if isinstance(patterns, str):
        patterns = [patterns]
    rets = []
    for line in response.split("\n"):
        line = line.replace("**", "").strip()  # 移除Markdown加粗标记
        for pattern in patterns:
            if pattern:
                matchs = re.findall(pattern, line)
            else:
                matchs = [line]  # 如果没有提供模式，则直接使用整行
            if len(matchs) >= 1:
                rets.append(matchs[0])
                break
    if not ignore_empty:
        assert rets, "Failed to match llm output"  # 确保有匹配结果
    if mode == "match_first":
        return rets[0]
    if mode == "match_last":
        return rets[-1]
    if mode == "match_all":
        return rets
    return None
