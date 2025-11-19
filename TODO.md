# 复现AI医院待办（Base 斯坦福小镇）

## 项目Deadline

- 由于5月20号交毕业论文成稿，所以项目必须在5月12号之前完成，否则无法写论文。
- 项目大致分六大模块（除了界面，只有各自负责的模块才能写入各自的论文）：
  1. `Tool`由王嘉伟和艾力扎提完成。
  2. `Environment`由薛亮完成。
  3. `Profile`由艾力扎提完成。
  4. `Memory`由王嘉伟完成。
  5. `Planning`由薛亮完成。
  6. `Evaluation`由三位同学共同完成，因为涉及到前面的所有模块。
- 以github的方式管理代码协作，如果不熟悉git，请阅读这份[教程](https://liaoxuefeng.com/books/git/introduction/index.html)。

## 0 前置说明

- 必读的两篇论文，否则无法理解该项目的代码设计：
  - 斯坦福小镇（[arxiv链接](https://arxiv.org/abs/2304.03442)）
  - 清华代理医院,（[arxiv链接](https://arxiv.org/abs/2405.02957)）

- 建议使用[cursor](https://www.cursor.com/cn)IDE，但是谨防滥用，以免使项目代码失控，影响其他成员的代码实现。在cursor在做出代码覆盖前，请必须理解它的实现和副作用。

- 模拟场景的地图编辑软件使用[tiled](https://www.mapeditor.org/)。
- 整个项目的代码已经逐行加上详细的注释，在[README](README.md)的后半部分也有各代码模块的实现说明，建议认真阅读。
- ollama的安装见[文档](docs/ollama.md)，项目统一使用`qwen2.5-7b`作为LLM基座，`bge-m3`作为文本嵌入模型。

## 1 医学知识库爬取（Tool）【王嘉伟和艾力扎提负责】

清华代理医院使用了`百度健康`和`丁香医生`网站里面的医典作为医学知识，需要实现爬虫脚本将网页的数据爬取下来。

- [ ] 【王嘉伟】从[丁香医生网站](https://dxy.com/diseases/1645)中爬取各科室常见疾病列表，及其简介，症状、病因信息。
- [ ] 【艾力扎提】从[百度健康](https://jiankang.baidu.com/widescreen/entitylist)中爬取各种疾病的医典。

## 2 地图重绘（Environment）【薛亮负责】

建议先不要修改地图，只修改斯坦福小镇中已有的房间，将其中的居民房的名称改一下即可，比如“约翰的家”直接改为“大药房”等。等熟悉了项目的导航系统后再重绘地图。

- [ ] 【薛亮】将Agent Hospital中的关键地点定义好（通过修改地点名称），包括分诊台、大药房、急诊、各科室房间、医学资料室、住院部。
- [ ] 【薛亮】待其它核心工作完成后，再使用tiled重绘斯坦福小镇地图。

提供一个tilemap.json转maze.json的一个[开源工具](https://github.com/jiejieje/tiled_to_maze.json)，注意要遵循仓库里面的[pdf文档](https://github.com/jiejieje/tiled_to_maze.json/blob/main/%E4%BD%BF%E7%94%A8%E6%95%99%E7%A8%8B.pdf)说明操作，否则无法成功（[相关issue](https://github.com/jiejieje/tiled_to_maze.json/issues/2)）。

## 3 病人Agent生成管道（Profile）【艾力扎提负责】

- [ ] 【艾力扎提】复现Patient Agent的生成管道，封装为一个函数`generate_patient_agent(disease: str) → Dict`。输入是具体的疾病。输出大概是Patient Agent的完整背景，包括疾病所属科室、人口信息、病史、症状、医学报告检查等。具体见清华代理医院论文中的page 5（Patient Agent Generation小节）
- [ ] 【艾力扎提】实现在斯坦福小镇上动态生成一个Patient Agent，过程大致如下：
    - 调用`generation_patient_agent`函数得到Patient Agent的背景。
    - 从地图的某一个坐标中让该Patient Agent在模拟器运行过程中出现。

## 4 医生Agent记忆机制构建（Memory）【王嘉伟负责】

- [ ] 【王嘉伟】定义医疗案例库的输入输出接口，以及存储检索机制。实际上以问答对存储，论文原文如下：
    
    > (清华代理医院中的Appendix B.2) As a result, we construct a medical case base for each doctor agent to store the successful decisions in a similar way. The medical case base is structured in the format of question-answer pairs, where the question details the medical condition requiring decision-making, and the answer contains the validated response.
    > 
- [ ] 【王嘉伟】定义医疗经验库的输入输出接口，以及存储检索机制。
    
    > (Appendix B.3) 机制包括三个组件：
    > 
    > 1. 经验反思：从失败的案例中提炼出待验证的经验。
    > 2. 经验验证：使用医疗案例库中的典型案例验证将待验证的经验，如果失败则清除，如果成功则收录为正式的经验。
    > 3. 经验精炼：统一正式经验的自然语言描述格式。（该格式论文中没有具体描述，需自行设计，比如：“某疾病在某种情况下应该如何处理”、“某症状在某种情况下是某种疾病”等等）。

## 5 医患问诊和医生学习（Planning）【薛亮负责】

这一块难度高一些，需要熟悉斯坦福小镇的代码运行逻辑后，再去修改Agent动作的衔接提示词和代码，确保所有Agent的整个生命周期运转流畅。

### 5.1 在工作时间

- [ ]  问诊：病人从家里出发→护士站询问分诊→病人与医生交谈→医生给出诊断和治疗方案。
- [ ]  取药：患者拿着医生的处方去药房取药。
- [ ]  治疗：患者回家执行治疗方案→使用医学知识库对医生的治疗方案进行评估→结局：痊愈或失败。
- [ ]  反馈：无论痊愈还是治疗无效，患者均会前往护士站告知，护士得知后，将自动触发该疾病的医疗案例库（治疗成功时）或经验库（治疗失败时）更新。
- [ ]  终止：结束该患者Patient在模拟世界中的生命周期（即从模拟世界中消失，留出空间给未来的虚拟患者）。

### 5.2 在空余时间

- [ ]  学习：医生从医学知识库中随机选择一个文档进行阅读，并将其中的知识点提炼为QA对，然后存储到该医生的案例库中（需要实现冗余机制，防止新学习的知识已经存在于案例库中）。

## 6 量化评估（Evaluation）

- [ ]  抽取各疾病的医学案例库和经验库，写一个Prompt，让LLM在案例库和经验库的支持下（RAG过程）做医学选择题MedQA，计算Accuracy。