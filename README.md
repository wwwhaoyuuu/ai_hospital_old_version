简体中文 | [English](./README_en.md)

# 生成式智能体（Generative Agents）深度汉化版

斯坦福AI小镇由斯坦福大学和谷歌于2023年8月开源，由25个智能体组成的虚拟世界，模拟了真实的人类生活。

25个智能体完全由ChatGPT驱动，自主组织派对、参加会议、在情人节筹办各种活动。他们能够展现出与人类相似的生活模式和行为习惯。

Generative Agents的原始代码工程化程度较低，难以持续维护或拓展功能，且时隔一年多，中文LLM的能力也已胜任此类任务。因此，我们对原项目进行了重构+深度汉化，旨在为中文用户提供一个利于维护的基础版本，以便后续实验或尝试更多玩法。

[wounderland](https://github.com/Archermmt/wounderland)项目是原[Generative Agents](https://github.com/joonspk-research/generative_agents)项目的重构版本，结构良好且代码质量远优于原版，因此本项目基于wounderland开发。

主要工作：

- 重写全部提示语，将智能体的"母语"切换为中文，以便对接Qwen-2.5或GLM-4等中文模型；
- 针对中文特点和Qwen2.5-7b/14b模型的能力，优化中文提示语及智能体之间的对话起止逻辑；
- 所有提示语模板化，便于后期维护；
- 修正原版的小问题（例如wounderland原版中智能体在入睡后便不再醒来）；
- 增加对本地Ollama API的支持，同时将LlamaIndex embedding也接入Ollama，实现完全本地部署，降低实验成本。*Ollama安装及配置可参考[ollama.md](docs/ollama.md)*；
- 增加"断点恢复"等特性；
- 回放界面基于原Generative Agents前端代码精简，同时将智能体活动的时间线及对话内容保存至Markdown文档。

回放画面：

![snapshot](docs/resources/snapshot.png)

*注：地图及人物名称也同步汉化，是为了避免LLM在遇到中英混杂的上下文时，切换到英文语境。*

## 1. 准备工作

### 1.1 获取代码：

```
git clone https://github.com/x-glacier/GenerativeAgentsCN.git
cd GenerativeAgentsCN
```

### 1.2 配置大语言模型（LLM）

修改配置文件 `generative_agents/data/config.json`:
1. 默认使用[Ollama](https://ollama.com/)加载本地量化模型，并提供OpenAI兼容API。需要先拉取量化模型（参考[ollama.md](docs/ollama.md)），并确保`base_url`和`model`与Ollama中的配置一致。
2. 如果希望调用其他厂商的API，需要在`api_keys`中填入对应的key，并根据API文档修改`base_url`和`model`。

### 1.3 安装python依赖

建议先使用anaconda3创建并激活虚拟环境：

```
conda create -n generative_agents_cn python=3.11
conda activate generative_agents_cn
```

安装依赖：

```
pip install -r requirements.txt
```

## 2. 运行虚拟小镇

```
cd generative_agents
python start.py --name sim-test --start "20240213-09:30" --step 10 --stride 10
```

参数说明:
- `name` - 每次启动虚拟小镇，需要设定唯一的名称，用于事后回放。
- `start` - 虚拟小镇的起始时间。
- `resume` - 在运行结束或意外中断后，从上次的"断点"处，继续运行虚拟小镇。
- `step` - 在迭代多少步之后停止运行。
- `stride` - 每一步迭代在虚拟小镇中对应的时间（分钟）。假如设定`--stride 10`，虚拟小镇在迭代过程中的时间变化将会是 9:00，9:10，9:20 ...

## 3. 回放

### 3.1 生成回放数据

```
python compress.py --name <simulation-name>
```

运行结束后将在`results/compressed/<simulation-name>`目录下生成回放数据文件`movement.json`。同时还将生成`simulation.md`，以时间线方式呈现每个智能体的状态及对话内容。

### 3.2 启动回放服务

```
python replay.py
```

通过浏览器打开回放页面（地址：`http://127.0.0.1:5000/?name=<simulation-name>`），可以看到虚拟小镇中的居民在各个时间段的活动。

*可通过方向键移动画面*

参数说明  
- `name` - 启动虚拟小镇时设定的名称。
- `step` - 回放的起始步数，0代表从第一帧开始回放，预设值为0。
- `speed` - 回放速度（0-5），0最慢，5最快，预设值为2。
- `zoom` - 画面缩放比例，预设值为0.8。

发布版本中内置了名为`example`的回放数据（由qwen2.5:32b-instruct-q4_K_M生成）。若希望以较快速度从头开始回放，画面缩放比例为0.6，则对应的url是：
http://127.0.0.1:5000/?name=example&step=0&speed=2&zoom=0.6

也可直接打开[simulation.md](generative_agents/results/compressed/example/simulation.md)，查看`example`中所有人物活动和对话信息。

### 3.3. 回放截图

*画面中对话内容由qwen2.5:14b-instruct-q4_K_M生成*

小镇全景

![小镇全景](docs/resources/snapshot1.gif)

公园

![公园](docs/resources/snapshot2.gif)

咖啡馆

![咖啡馆](docs/resources/snapshot3.gif)

教室

![教室](docs/resources/snapshot4.gif)

## 4. 参考资料

### 4.1 论文

[Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/abs/2304.03442)

### 4.2 代码

[Generative Agents](https://github.com/joonspk-research/generative_agents)

[wounderland](https://github.com/Archermmt/wounderland)

### 4.3 博客

[wounderland](https://www.zhihu.com/search?type=content&q=wounderland)

# 5 源码流程图

见[simulation_flowchart.md](simulation_flowchart.md)

# 6 源码实现说明

## 整体结构

这个项目是一个基于LLM的智能体模拟系统，实现了一个虚拟世界，其中的智能体可以互相交流并自主行动。以下是阅读顺序和重点文件：

### 1. 入口文件

首先从 `generative_agents/start.py` 开始，这是项目的主入口文件，了解整个系统的启动流程：

- 命令行参数解析
- 配置加载
- 游戏创建和运行

### 2. 核心模块

接下来应该阅读以下核心模块：

#### 2.1 游戏引擎 - `generative_agents/modules/game.py`

这个文件定义了 `Game` 类，是整个模拟系统的核心，负责：

- 游戏初始化过程，包括地图和智能体的创建
- 智能体思考和行动的处理流程
- 状态记录和日志管理
- 资源加载和游戏重置功能
- 全局游戏实例的创建和获取方法

#### 2.2 智能体 - `generative_agents/modules/agent.py`

这个文件定义了 `Agent` 类，是智能体的核心实现：

- 记忆系统
    - 如何感知周围环境（percept方法）
    - 如何存储和检索记忆（add_concept方法）
    - 如何进行反思和整合记忆（reflect方法）
- 决策系统
    - 如何制定日程计划（make_schedule方法）
    - 如何决定下一步行动（determine_action方法）
    - 如何对周围事件做出反应（reaction方法）
- 交互系统
    - 如何与其他智能体交谈（chat_with方法）
    - 如何等待其他智能体（wait_other方法）
    - 如何移动到目标位置（find_path和move方法）
- 大语言模型集成
    - 如何使用LLM生成响应（completion方法）
    - 如何处理提示语模板（各种调用prompt函数的地方）

#### 2.3 地图系统 - `generative_agents/modules/maze.py`

负责虚拟环境的地图表示和寻路

1. 地图的基本结构：
    - Tile类：表示地图上的单个格子，包含位置信息、地址层级和事件存储
    - Maze类：管理整个地图系统，提供格子访问、路径查找和空间关系处理等功能
2. 地址系统：
    - 每个格子都有一个分层地址结构：世界(world) → 区域(sector) → 场所(arena) → 物体(game_object)
    - 通过地址可以在地图中快速定位特定类型的位置
3. 事件系统：
    - 格子可以存储和管理多个事件对象
    - 事件可以根据主体(subject)添加、更新或移除
4. 路径查找：
    - 使用广度优先搜索(BFS)算法寻找最短路径
    - 考虑了碰撞检测，避免穿越不可通行的格子
5. 感知范围：
    - 智能体可以感知周围一定范围内的事件和对象
    - 支持不同的感知模式，如矩形区域感知

### 3. 子模块

然后可以深入了解各个子模块：

#### 3.1 提示语系统 - `generative_agents/modules/prompt/scratch.py`

定义了与大语言模型交互的各种提示语模板

##### Scratch类运行逻辑

`Scratch`类是智能体与大语言模型交互的核心，负责生成各类提示语并处理模型返回的响应。其工作流程如下：

1. **提示语构建机制**
   - `build_prompt`方法：从模板文件读取内容，并使用智能体信息填充变量
   - `_base_desc`方法：生成智能体的基础描述，用于各种提示语的开头部分

2. **情感与日程规划相关提示**
   - `prompt_poignancy_event/chat`：评估事件/对话的情感强度，影响记忆重要性
   - `prompt_wake_up`：根据智能体特性确定起床时间
   - `prompt_schedule_init`：初步规划一天的主要活动
   - `prompt_schedule_daily`：详细规划每小时的活动
   - `prompt_schedule_decompose`：将大块活动分解为小步骤
   - `prompt_schedule_revise`：当计划被打断时修改剩余日程

3. **空间移动相关提示**
   - `prompt_determine_sector/arena/object`：决定去往哪个区域/场所/物体
   - 基于当前计划和智能体特性选择最合适的目标位置

4. **事件生成与描述**
   - `prompt_describe_emoji`：为行动选择表情符号
   - `prompt_describe_event`：格式化事件描述为主语、谓语、宾语结构
   - `prompt_describe_object`：描述与物体交互后的状态变化

5. **交互与对话机制**
   - `prompt_decide_chat`：决定是否开始对话
   - `prompt_decide_chat_terminate`：决定何时结束对话
   - `prompt_decide_wait`：决定是否等待他人
   - `prompt_generate_chat`：生成对话内容
   - `prompt_summarize_chats`：对话结束后进行总结

6. **记忆检索与反思**
   - `prompt_reflect_focus/insights`：从记忆中提取重要问题和洞察
   - `prompt_reflect_chat_planing/memory`：对话后对计划和记忆的反思
   - `prompt_retrieve_plan/thought/currently`：检索重要计划、想法及当前状态

7. **模型响应处理机制**
   - 每个提示方法都包含三部分：提示构建、回调函数和默认值
   - 回调函数使用正则表达式从模型响应中提取结构化信息
   - 默认值(failsafe)在模型响应解析失败时提供兜底方案，确保系统稳定性

这一设计使系统能够在保持高度灵活性的同时，有效处理模型输出的不确定性，使智能体表现出连贯、合理的行为模式。

#### 3.2 记忆系统 - `generative_agents/modules/memory/`

记忆系统是智能体思维和行为的基础，实现了针对不同类型信息的存储、检索和关联能力，结构如下：

##### 3.2.1 主要组件

1. **事件类（Event）- `event.py`**
   - 以主谓宾（subject-predicate-object）结构表示发生的事件
   - 支持字符串化表示、哈希计算和等价比较
   - 提供灵活的描述获取方法，可选择是否包含主体

2. **行动类（Action）- `action.py`**
   - 表示智能体的具体行动，包含事件、开始时间和持续时间
   - 提供完成状态判断、摘要生成和序列化功能
   - 支持带物体交互的行动表示

3. **日程表类（Schedule）- `schedule.py`**
   - 管理智能体的日常活动计划，包括创建、分解和修改计划
   - 支持获取当前正在执行的计划和子计划
   - 根据活动类型智能判断是否需要进一步分解（如睡觉活动通常不需分解）

4. **空间记忆类（Spatial）- `spatial.py`**
   - 管理智能体对虚拟世界空间的认知，以树形结构存储空间层次
   - 提供特殊地点的快速查找和随机地址生成功能
   - 支持动态添加新地点到空间认知中

5. **概念类和关联系统（Concept & Associate）- `associate.py`**
   - 概念类（Concept）：以结构化方式表示事件、想法或对话
   - 关联系统（Associate）：管理长期记忆的核心，实现以下功能：
     - 基于向量索引存储和检索记忆
     - 综合考虑近期度、相关性和重要性进行记忆排序
     - 支持按类型（事件、想法、对话）检索相关记忆
     - 自动处理记忆的过期和清理

##### 3.2.2 记忆检索机制

记忆检索采用多因素排序策略，平衡以下三个关键维度：

1. **近期度（Recency）**
   - 最近发生的记忆获得更高的权重
   - 使用衰减因子（recency_decay）随时间降低权重
   - 确保智能体优先考虑近期发生的事件

2. **相关性（Relevance）**
   - 基于语义相似度计算查询与记忆的匹配程度
   - 使用嵌入模型将文本转换为向量并计算相似度
   - 确保检索结果与当前情境相关

3. **重要性（Importance）**
   - 基于情感强度（poignancy）评估记忆的重要性
   - 重要事件（如情感冲击大的事件）有更高的权重
   - 确保关键记忆不会被时间淹没

这种多维度的记忆检索机制模拟了人类的认知过程，使智能体能够智能地提取相关记忆，形成连贯的行为和对话模式。

##### 3.2.3 工作流程

1. **记忆形成**
   - 感知事件转换为Event对象
   - 通过LLM评估情感强度（poignancy）
   - 将事件存储为Concept节点并添加到向量索引

2. **记忆检索**
   - 基于当前情境构建查询
   - 通过Associate系统检索相关记忆
   - 对结果根据近期度、相关性和重要性重排序

3. **记忆整合**
   - 定期进行反思，生成高层次见解和想法
   - 将反思结果作为新的记忆存储
   - 清理过期或不重要的记忆，维持记忆系统高效运行

记忆系统的设计模拟了人类记忆的关键特性，包括易变性、关联性和情感依赖性，使智能体能够展现出自然、连贯的认知和行为模式。

#### 3.3 模型接口 - `generative_agents/modules/model/`

模型接口模块是系统与各种大语言模型通信的统一层，实现了灵活的多模型支持和错误处理机制。

##### 3.3.1 核心组件 - `llm_model.py`

该文件实现了与多种大语言模型的集成，采用抽象基类和工厂模式设计：

1. **模型抽象与统一接口**
   - `LLMModel`抽象基类：定义了所有模型必须实现的通用接口
   - 统一的`embedding`和`completion`方法：对外提供一致的API，隐藏不同模型的实现差异
   - 内置的错误处理和重试机制：增强系统稳定性，防止单次API调用失败导致整个系统崩溃

2. **多模型支持**
   - 支持五种不同的模型接口：
     - `OpenAILLMModel`：支持OpenAI的GPT系列模型和嵌入模型
     - `OllamaLLMModel`：支持本地部署的开源模型，通过Ollama服务调用
     - `ZhipuAILLMModel`：支持智谱AI的GLM系列模型
     - `QIANFANLLMModel`：支持百度千帆平台的ERNIE系列和Yi系列模型
     - `SparkAILLMModel`：支持讯飞星火认知大模型的多个版本
   - 每个具体模型类实现了特定API的调用逻辑，确保与不同服务提供商的兼容性

3. **模型工厂机制**
   - `create_llm_model`工厂函数：根据配置动态创建合适的模型实例
   - 自动模型选择：基于配置和可用API密钥，系统会自动选择最合适的模型实现
   - 模型注册机制：使用装饰器（`@utils.register_model`）实现模型的自动注册，便于扩展

4. **响应处理与统计**
   - 响应解析工具：`parse_llm_output`函数使用正则表达式从LLM输出中提取结构化信息
   - 性能监控：内置的请求统计系统记录每个调用点的成功率和失败率
   - 回调处理机制：支持自定义回调函数处理模型响应，实现灵活的后处理逻辑

##### 3.3.2 实现特点

1. **错误恢复机制**
   - 多次重试：默认支持最多10次重试，确保网络波动不影响系统运行
   - 兜底返回：使用failsafe参数提供默认值，确保即使API完全不可用，系统仍能继续运行
   - 详细的错误日志：记录每次API调用的错误信息，便于诊断和调试

2. **性能优化**
   - 参数调优：为不同模型提供最佳默认参数（如temperature设置为接近0的值，确保输出稳定性）
   - 响应缓存：存储原始响应，便于后续分析和调试
   - 模型状态监控：自动禁用频繁失败的模型，避免继续浪费资源

3. **扩展性设计**
   - 松耦合结构：新增模型只需实现抽象基类，不需要修改现有代码
   - 统一的配置接口：所有模型使用相同的配置结构，简化配置管理
   - 模型自注册：通过装饰器实现模型自动注册，避免手动维护模型列表

##### 3.3.3 使用流程

1. **初始化阶段**
   - 从配置文件加载模型参数和API密钥
   - 调用`create_llm_model`创建合适的模型实例
   - 模型实例被传递给智能体系统，用于后续的交互

2. **运行时调用**
   - 智能体系统构建提示语（prompts）
   - 调用`completion`方法获取模型响应
   - 使用回调函数或`parse_llm_output`从响应中提取关键信息
   - 基于提取的信息更新智能体状态或执行相应动作

3. **向量嵌入生成**
   - 使用`embedding`方法将文本转换为向量表示
   - 向量表示被用于记忆系统中的语义搜索
   - 支持与不同嵌入模型的兼容，如OpenAI、智谱AI或Ollama的嵌入模型

这种模块化的设计使系统能够灵活地适应不同的大语言模型，并在不同API之间平滑切换，为智能体提供稳定可靠的推理能力。

### 4. 数据和配置

#### 4.1 配置文件 - `generative_agents/data/config.json`

系统的主要配置文件，包括模型配置、API密钥等

#### 4.2 资产文件 - `generative_agents/frontend/static/assets/`

包含地图和智能体配置文件

### 5. 可视化和回放

最后可以了解回放和压缩相关的代码：

- `generative_agents/compress.py` - 将模拟数据压缩为回放格式
- `generative_agents/replay.py` - 回放服务器
- `generative_agents/frontend/` - 前端可视化代码

## 阅读顺序建议

1. 先阅读 `README.md` 了解项目概况
2. 阅读 `start.py` 了解系统启动流程
3. 阅读 `modules/game.py` 和 `modules/agent.py` 了解核心系统
4. 根据需要深入各个子模块

## 重要概念

在阅读代码时，关注以下核心概念：

1. 智能体的Memory和Planning系统
2. LLM的提示语设计
3. 智能体之间的交互机制
4. 地图和环境表示