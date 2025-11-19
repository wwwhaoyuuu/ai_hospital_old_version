# GenerativeAgents 流程详细图

如果你使用的vscdoe或者cursor，可以下载下面的插件可视化mermaid流程图。

> Name: Markdown Preview Mermaid Support  
> Id: bierner.markdown-mermaid    
> Description: Adds Mermaid diagram and flowchart support to VS Code's builtin markdown preview   
> Version: 1.28.0   
> Publisher: bierner   
> VS Marketplace Link: https://marketplace.cursorapi.com/items?itemName=bierner.markdown-mermaid  
> 

流程图涵盖了GenerativeAgents模拟一个完整步骤的所有核心流程。每个流程图都详细展示了相应方法的执行过程、判断条件和分支。

## 1. 主模拟循环

```mermaid
flowchart TB
    %% 主模拟循环
    START([开始一个模拟步骤]) --> TIMER["获取时间控制器tilities.get_timer()"]
    TIMER --> PRINT_INFO["输出当前步骤信息步数和时间"]
    PRINT_INFO --> AGENT_LOOP["遍历每个智能体处理其思考和行动"]
    
    %% 智能体思考循环
    AGENT_LOOP --> AGENT_THINK["调用智能体的think方法game.agent_think(name, status)"]
    AGENT_THINK --> UPDATE_CONFIG["更新智能体配置信息添加到模拟配置中"]
    UPDATE_CONFIG --> UPDATE_POS["如果有路径计划，更新智能体位置和路径"]
    UPDATE_POS --> SAVE_COORDS["更新配置中的智能体坐标"]
    SAVE_COORDS --> CHK_NEXT["检查是否还有未处理的智能体"]
    CHK_NEXT -- "是" --> AGENT_LOOP
    CHK_NEXT -- "否" --> SAVE_STATE["保存当前模拟状态(时间和步数)"]
    
    %% 保存状态
    SAVE_STATE --> SAVE_JSON["保存模拟数据到JSON文件"]
    SAVE_JSON --> SAVE_CONV["保存对话数据到JSON文件"]
    SAVE_CONV --> TIME_STRIDE["如果设置了步幅，推进模拟时间"]
    TIME_STRIDE --> END([结束当前模拟步骤])
```

## 2. 智能体思考流程 (Agent.think方法)

```mermaid
flowchart TB
    THINK_START([开始智能体思考]) --> MOVE["更新位置并获取事件agent.move(status.coord, status.path)"]
    MOVE --> GET_SCHEDULE["获取当前日程计划agent.make_schedule()"]
    GET_SCHEDULE --> CHK_SLEEP{"检查是否为睡眠时间且智能体清醒"}
    
    CHK_SLEEP -- "是" --> SLEEP_PROCESS["处理睡眠状态创建睡眠行动"]
    CHK_SLEEP -- "否" --> CHK_AWAKE{"智能体是否清醒?"}
    
    CHK_AWAKE -- "是" --> PERCEPT["感知周围环境agent.percept()"]
    PERCEPT --> MAKE_PLAN["制定行动计划agent.make_plan(agents)"]
    MAKE_PLAN --> REFLECT["反思并更新记忆agent.reflect()"]
    
    CHK_AWAKE -- "否" --> CHK_SLEEP_END{"睡眠是否已结束?"}
    CHK_SLEEP_END -- "是" --> DETERMINE_ACTION["决定下一步行动agent._determine_action()"]
    CHK_SLEEP_END -- "否" --> COLLECT_EMOJI
    
    SLEEP_PROCESS --> COLLECT_EMOJI["收集表情符号信息用于可视化"]
    REFLECT --> COLLECT_EMOJI
    DETERMINE_ACTION --> COLLECT_EMOJI
    
    COLLECT_EMOJI --> UPDATE_PLAN["更新行动计划包括路径和表情"]
    UPDATE_PLAN --> RETURN_PLAN([返回行动计划])
```

## 3. 智能体感知流程 (Agent.percept方法)

```mermaid
flowchart TB
    PERCEPT_START([开始感知]) --> GET_SCOPE["获取感知范围内的所有位置maze.get_scope(coord, percept_config)"]
    GET_SCOPE --> UPD_SPATIAL["将位置信息添加到空间记忆spatial.add_leaf(tile.address)"]
    UPD_SPATIAL --> COLLECT_EVENTS["收集范围内的所有事件"]
    COLLECT_EVENTS --> SORT_EVENTS["按距离排序事件"]
    SORT_EVENTS --> PROCESS_EVENTS["处理带宽限制内的事件"]
    
    PROCESS_EVENTS --> CHK_RECENT{"检查是否为最近记忆"}
    CHK_RECENT -- "是，跳过" --> NEXT_EVENT
    CHK_RECENT -- "否，处理" --> CHK_IDLE{"是否为空闲事件?"}
    
    CHK_IDLE -- "是" --> CREATE_IDLE["创建低重要性概念"]
    CHK_IDLE -- "否" --> CREATE_EVENT["创建有意义的事件概念并添加到记忆"]
    
    CREATE_IDLE --> ADD_CONCEPT["添加到当前概念列表"]
    CREATE_EVENT --> ADD_CONCEPT
    ADD_CONCEPT --> NEXT_EVENT["处理下一个事件"]
    
    NEXT_EVENT -- "还有事件" --> CHK_RECENT
    NEXT_EVENT -- "事件处理完毕" --> FILTER_CONCEPTS["过滤掉自己产生的事件"]
    FILTER_CONCEPTS --> PERCEPT_END([结束感知流程])
```

## 4. 智能体反思流程 (Agent.reflect方法)

```mermaid
flowchart TB
    REFLECT_START([开始反思]) --> CHK_POIGNANCY{"情感强度是否达到阈值?"}
    CHK_POIGNANCY -- "否" --> REFLECT_END([结束反思])
    CHK_POIGNANCY -- "是" --> RETRIEVE_MEM["检索事件和思考记忆"]
    
    RETRIEVE_MEM --> CHK_NODES{"是否有记忆节点?"}
    CHK_NODES -- "否" --> REFLECT_END
    CHK_NODES -- "是" --> SORT_NODES["按最近访问时间排序并限制数量"]
    
    SORT_NODES --> GEN_FOCUS["生成反思焦点completion('reflect_focus')"]
    GEN_FOCUS --> RETRIEVE_FOCUS["根据焦点检索相关记忆associate.retrieve_focus()"]
    RETRIEVE_FOCUS --> GEN_INSIGHTS["为每组检索结果生成洞察completion('reflect_insights')"]
    
    GEN_INSIGHTS --> ADD_INSIGHTS["添加每个洞察到记忆_add_thought()"]
    ADD_INSIGHTS --> CHK_CHATS{"是否有对话记录?"}
    
    CHK_CHATS -- "是" --> COLLECT_CHAT_MEM["收集与其他智能体的对话记忆"]
    COLLECT_CHAT_MEM --> GEN_CHAT_PLAN["基于对话制定计划completion('reflect_chat_planing')"]
    GEN_CHAT_PLAN --> GEN_CHAT_MEM["基于对话形成记忆completion('reflect_chat_memory')"]
    
    CHK_CHATS -- "否" --> RESET_POIGNANCY["重置情感强度和对话记录"]
    GEN_CHAT_MEM --> RESET_POIGNANCY
    RESET_POIGNANCY --> REFLECT_END
```

## 5. 智能体制定行动计划 (Agent.make_plan方法)

```mermaid
flowchart TB
    PLAN_START([开始制定计划]) --> TRY_REACTION["尝试对周围事件做出反应_reaction(agents)"]
    TRY_REACTION --> CHK_REACTION{"是否产生反应?"}
    CHK_REACTION -- "是" --> PLAN_END([结束计划制定])
    
    CHK_REACTION -- "否" --> CHK_PATH{"是否有移动路径?"}
    CHK_PATH -- "是" --> PLAN_END
    
    CHK_PATH -- "否" --> CHK_ACTION_FINISHED{"当前行动是否完成?"}
    CHK_ACTION_FINISHED -- "否" --> PLAN_END
    CHK_ACTION_FINISHED -- "是" --> DETERMINE_NEXT["决定下一步行动_determine_action()"]
    DETERMINE_NEXT --> PLAN_END
```

## 6. 决定下一步行动 (Agent._determine_action方法)

```mermaid
flowchart TB
    DETERMINE_START([开始决定行动]) --> GET_PLAN["获取当前计划和详细计划schedule.current_plan()"]
    GET_PLAN --> PREPARE_DESC["准备描述列表包含主计划和细节计划"]
    PREPARE_DESC --> FIND_ADDRESS["尝试查找计划对应的位置地址spatial.find_address()"]
    
    FIND_ADDRESS --> CHK_ADDRESS{"是否找到地址?"}
    CHK_ADDRESS -- "是" --> CREATE_EVENTS
    CHK_ADDRESS -- "否" --> DETERMINE_LOC["确定新位置(区域、场所、对象)"]
    DETERMINE_LOC --> CREATE_EVENTS
    
    CREATE_EVENTS["创建智能体事件和对象事件"] --> SET_EMOJI["设置事件表情符号"]
    SET_EMOJI --> CREATE_ACTION["创建并返回行动对象Action(event, obj_event)"]
    CREATE_ACTION --> DETERMINE_END([结束行动决定])
```

## 7. 智能体反应 (Agent._reaction方法)

```mermaid
flowchart TB
    REACTION_START([开始处理反应]) --> FIND_FOCUS["查找反应焦点优先考虑与其他智能体相关的概念"]
    FIND_FOCUS --> CHK_FOCUS{"是否找到焦点?且焦点是智能体"}
    CHK_FOCUS -- "否" --> REACTION_FAIL([返回失败])
    
    CHK_FOCUS -- "是" --> GET_RELATION["获取相关智能体和关系信息"]
    GET_RELATION --> TRY_CHAT["尝试与其他智能体交谈_chat_with(other, focus)"]
    
    TRY_CHAT --> CHK_CHAT{"对话是否成功?"}
    CHK_CHAT -- "是" --> REACTION_SUCCESS([返回成功])
    CHK_CHAT -- "否" --> TRY_WAIT["尝试等待其他智能体_wait_other(other, focus)"]
    
    TRY_WAIT --> CHK_WAIT{"等待是否成功?"}
    CHK_WAIT -- "是" --> REACTION_SUCCESS
    CHK_WAIT -- "否" --> REACTION_FAIL
```

## 8. 智能体对话 (Agent._chat_with方法)

```mermaid
flowchart TB
    CHAT_START([开始对话处理]) --> CHK_SCHEDULE{"双方是否完成日程初始化?"}
    CHK_SCHEDULE -- "否" --> CHAT_FAIL([返回失败])
    
    CHK_SCHEDULE -- "是" --> CHK_SKIP{"是否应该跳过反应?_skip_react(other)"}
    CHK_SKIP -- "是" --> CHAT_FAIL
    
    CHK_SKIP -- "否" --> CHK_OTHER_PATH{"对方是否在移动?"}
    CHK_OTHER_PATH -- "是" --> CHAT_FAIL
    
    CHK_OTHER_PATH -- "否" --> CHK_IN_CHAT{"任一方是否已在对话中?"}
    CHK_IN_CHAT -- "是" --> CHAT_FAIL
    
    CHK_IN_CHAT -- "否" --> GET_HIST["检索与对方的历史对话"]
    GET_HIST --> CHK_RECENT_CHAT{"上次对话是否在一小时内?"}
    CHK_RECENT_CHAT -- "是" --> CHAT_FAIL
    
    CHK_RECENT_CHAT -- "否" --> DECIDE_CHAT["决定是否要开始对话completion('decide_chat')"]
    DECIDE_CHAT --> CHK_DECIDE{"决定是否对话?"}
    CHK_DECIDE -- "否" --> CHAT_FAIL
    
    CHK_DECIDE -- "是" --> INIT_CHAT["初始化对话状态开始时间和对话列表"]
    INIT_CHAT --> GET_RELATIONS["获取双方关系概述"]
```

## 8.1 智能体对话循环

```mermaid
flowchart TB
    GET_RELATIONS["获取双方关系概述"] --> CHAT_LOOP["开始对话循环(最多chat_iter轮)"]
    CHAT_LOOP --> GEN_SELF["生成自己的对话内容completion('generate_chat')"]
    
    GEN_SELF --> CHK_ROUND{"是否为第1轮之后?"}
    CHK_ROUND -- "是" --> CHK_REPEAT_SELF["检查是否出现'复读'现象completion('generate_chat_check_repeat')"]
    CHK_ROUND -- "否" --> ADD_CHAT_SELF["添加对话到列表"]
    
    CHK_REPEAT_SELF --> CHK_END_REPEAT{"是否确认结束?"}
    CHK_END_REPEAT -- "是" --> END_CHAT["结束对话循环"]
    CHK_END_REPEAT -- "否" --> ADD_CHAT_SELF
    
    ADD_CHAT_SELF --> CHK_TERMINATE_SELF{"是否为第1轮之后?检查话题是否结束"}
    CHK_TERMINATE_SELF -- "是" --> CHK_END_TOPIC{"是否确认结束?"}
    CHK_TERMINATE_SELF -- "否" --> GEN_OTHER["生成对方的对话内容other.completion('generate_chat')"]
    
    CHK_END_TOPIC -- "是" --> END_CHAT
    CHK_END_TOPIC -- "否" --> GEN_OTHER
    
    GEN_OTHER --> CHK_ROUND_OTHER{"是否为第1轮之后?"}
    CHK_ROUND_OTHER -- "是" --> CHK_REPEAT_OTHER["检查是否出现'复读'现象completion('generate_chat_check_repeat')"]
    CHK_ROUND_OTHER -- "否" --> ADD_CHAT_OTHER["添加对话到列表"]
    
    CHK_REPEAT_OTHER --> CHK_END_REPEAT_OTHER{"是否确认结束?"}
    CHK_END_REPEAT_OTHER -- "是" --> END_CHAT
    CHK_END_REPEAT_OTHER -- "否" --> ADD_CHAT_OTHER
    
    ADD_CHAT_OTHER --> CHK_TERMINATE_OTHER["检查话题是否结束completion('decide_chat_terminate')"]
    CHK_TERMINATE_OTHER --> CHK_END_TOPIC_OTHER{"是否确认结束?"}
    CHK_END_TOPIC_OTHER -- "是" --> END_CHAT
    CHK_END_TOPIC_OTHER -- "否" --> CHK_MORE_ROUNDS{"是否还有更多轮次?"}
    
    CHK_MORE_ROUNDS -- "是" --> CHAT_LOOP
    CHK_MORE_ROUNDS -- "否" --> END_CHAT
    
    END_CHAT --> SAVE_GLOBAL["记录对话到全局对话历史"]
    SAVE_GLOBAL --> LOG_CHAT["记录对话内容到日志"]
    LOG_CHAT --> SUMMARIZE["总结对话内容completion('summarize_chats')"]
    SUMMARIZE --> CALC_DURATION["计算对话持续时间"]
    
    CALC_DURATION --> UPDATE_SCHEDULE["更新双方的日程安排schedule_chat()"]
    UPDATE_SCHEDULE --> CHAT_SUCCESS([返回成功])
```

## 9. 智能体等待 (Agent._wait_other方法)

```mermaid
flowchart TB
    WAIT_START([开始等待处理]) --> CHK_SKIP_WAIT{"是否应该跳过反应?_skip_react(other)"}
    CHK_SKIP_WAIT -- "是" --> WAIT_FAIL([返回失败])
    
    CHK_SKIP_WAIT -- "否" --> CHK_PATH_WAIT{"是否有移动路径?"}
    CHK_PATH_WAIT -- "否" --> WAIT_FAIL
    
    CHK_PATH_WAIT -- "是" --> CHK_SAME_LOC{"是否在对方所在位置?"}
    CHK_SAME_LOC -- "否" --> WAIT_FAIL
    
    CHK_SAME_LOC -- "是" --> DECIDE_WAIT["决定是否等待completion('decide_wait')"]
    DECIDE_WAIT --> CHK_DECIDE_WAIT{"决定是否等待?"}
    CHK_DECIDE_WAIT -- "否" --> WAIT_FAIL
    
    CHK_DECIDE_WAIT -- "是" --> LOG_WAIT["记录等待决定"]
    LOG_WAIT --> GET_TIME["获取当前时间"]
    GET_TIME --> CALC_WAIT["计算等待时间(对方行动结束时间 - 当前时间)"]
    
    CALC_WAIT --> CREATE_WAIT_EVENT["创建等待事件带⌛表情符号"]
    CREATE_WAIT_EVENT --> REVISE_SCHEDULE["修改日程安排revise_schedule()"]
    REVISE_SCHEDULE --> WAIT_SUCCESS([返回成功])
```

## 10. 智能体日程安排 (Agent.make_schedule方法)

```mermaid
flowchart TB
    SCHEDULE_START([开始日程安排]) --> CHK_SCHEDULED{"是否已安排日程?"}
    CHK_SCHEDULED -- "是" --> GET_CURRENT["获取当前计划"]
    
    CHK_SCHEDULED -- "否" --> CREATE_SCHEDULE["创建新的日程表"]
    CREATE_SCHEDULE --> UPD_CURRENTLY["更新当前状态描述"]
    UPD_CURRENTLY --> REC_CREATE_TIME["记录日程创建时间"]
    REC_CREATE_TIME --> DETERMINE_WAKEUP["确定起床时间completion('wake_up')"]
    DETERMINE_WAKEUP --> CREATE_INIT["创建初始日程completion('schedule_init')"]
    
    CREATE_INIT --> GEN_SCHEDULE["生成全天日程completion('schedule_daily')"]
    GEN_SCHEDULE --> CONVERT_TIME["将时间字符串转换为分钟数"]
    CONVERT_TIME --> ADD_PLANS["添加计划到日程表"]
    ADD_PLANS --> CREATE_THOUGHT["创建思考记录"]
    CREATE_THOUGHT --> ADD_CONCEPT_THOUGHT["添加思考概念到记忆"]
    
    ADD_CONCEPT_THOUGHT --> GET_CURRENT
    GET_CURRENT --> CHK_DECOMPOSE{"是否需要分解当前计划?"}
    CHK_DECOMPOSE -- "否" --> RETURN_PLAN_SCHEDULE([返回当前计划])
    
    CHK_DECOMPOSE -- "是" --> DECOMPOSE_SCHEDULE["分解当前计划为更具体的步骤completion('schedule_decompose')"]
    DECOMPOSE_SCHEDULE --> UPDATE_PLAN_DEC["更新计划的分解步骤"]
    UPDATE_PLAN_DEC --> RETURN_PLAN_SCHEDULE
```

## 11. 智能体移动 (Agent.move方法)

```mermaid
flowchart TB
    MOVE_START([开始移动处理]) --> INIT_EVENTS["初始化事件字典"]
    
    INIT_EVENTS --> CHK_COORD{"是否已有坐标且与目标不同?"}
    CHK_COORD -- "是" --> UPDATE_OLD_POS["处理离开原位置移除事件并更新对象状态"]
    CHK_COORD -- "否" --> CHK_PATH_MOVE
    
    UPDATE_OLD_POS --> COLLECT_OLD_EVENTS["收集原位置上的其他事件"]
    COLLECT_OLD_EVENTS --> CHK_PATH_MOVE{"是否指定了路径?"}
    
    CHK_PATH_MOVE -- "否" --> UPDATE_NEW_POS["更新新位置上的事件"]
    CHK_PATH_MOVE -- "是" --> SKIP_UPDATE
    
    UPDATE_NEW_POS --> SKIP_UPDATE["跳过路径更新"]
    SKIP_UPDATE --> UPD_AGENT_POS["更新智能体的坐标和路径"]
    UPD_AGENT_POS --> RETURN_EVENTS([返回收集到的事件])
```

## 12. 寻找路径 (Agent.find_path方法)

```mermaid
flowchart TB
    PATH_START([开始寻找路径]) --> GET_ADDRESS["获取当前事件的地址"]
    GET_ADDRESS --> CHK_EXISTING_PATH{"是否已有路径?"}
    CHK_EXISTING_PATH -- "是" --> RETURN_PATH([返回现有路径])
    
    CHK_EXISTING_PATH -- "否" --> CHK_AT_DEST{"是否已在目标位置?"}
    CHK_AT_DEST -- "是" --> RETURN_EMPTY([返回空路径])
    
    CHK_AT_DEST -- "否" --> CHK_WAITING{"是否处于等待状态?"}
    CHK_WAITING -- "是" --> RETURN_EMPTY
    
    CHK_WAITING -- "否" --> CHK_TARGET_TYPE{"目标是什么类型?"}
    CHK_TARGET_TYPE -- "智能体" --> GET_AROUND["获取目标智能体周围的位置"]
    CHK_TARGET_TYPE -- "地址" --> GET_TILES["获取地址对应的所有位置"]
    
    GET_AROUND --> CHK_AT_TARGET{"是否已在目标位置之一?"}
    GET_TILES --> CHK_AT_TARGET
    
    CHK_AT_TARGET -- "是" --> RETURN_EMPTY
    CHK_AT_TARGET -- "否" --> FILTER_TARGETS["过滤掉需要忽略的目标位置"]
    
    FILTER_TARGETS --> CHK_HAS_TARGETS{"是否有可用的目标位置?"}
    CHK_HAS_TARGETS -- "否" --> RETURN_EMPTY
    
    CHK_HAS_TARGETS -- "是" --> CHK_TOO_MANY{"目标位置是否过多?"}
    CHK_TOO_MANY -- "是" --> SAMPLE_TARGETS["随机选择部分位置"]
    CHK_TOO_MANY -- "否" --> CALC_PATHS
    
    SAMPLE_TARGETS --> CALC_PATHS["计算到每个目标位置的路径"]
    CALC_PATHS --> SELECT_SHORTEST["选择最短的路径"]
    SELECT_SHORTEST --> RETURN_PATH_RESULT([返回路径])
```


