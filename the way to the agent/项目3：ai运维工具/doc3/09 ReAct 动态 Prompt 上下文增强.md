## **一、本章诉求**

本章的目标，是在 `walissh-server` 工程里，为 ReAct Case 层增加一套**动态 Prompt 构建体系**，核心包括：

- **定义 Prompt 上下文值对象：通过** `PromptContextVO` **承载环境信息、最近命令、里程碑事件三类动态上下文。**
    
- **实现动态 Prompt 构建器：**`DynamicPromptBuilder` **负责把上下文组装成结构化的消息前缀（**`[系统环境]`**、**`[最近执行的命令]`**、**`[关键事件]`**）。**
    
- **实现里程碑追踪器：**`MilestoneTracker` **基于正则规则自动识别用户纠偏、任务完成、任务切换、工具报错等关键事件，并按会话维度缓存。**
    
- **收口 Prompt 领域服务：通过** `IPromptService` **统一对外提供“环境采集 + 里程碑记录 + 消息富化”能力，Case 层只依赖接口，不碰内部组件。**
    
- **改造 AiCallNode 注入逻辑：在每轮调用模型前，自动构建富化消息（原始消息 + 动态前缀），并在工具执行后记录命令与里程碑。**
    
- **危险命令拦截：在** `SshExecuteAdkTool` **中通过正则识别** `rm -rf /`**、**`dd if=`**、**`mkfs.` **等高危命令，直接拒绝执行。**
    
- **扩展 DynamicContext：增加** `recentCommands` **最近命令缓存，支撑跨轮次的命令记忆。**
    

如果说上一节是“让 AI 跑得有章法”，这一节就是“让 AI 跑得有脑子、有分寸”。
## **二、流程设计**

这一节的核心变化，发生在 `AiCallNode` 调用模型之前和工具执行之后。上一节的链路是“用户消息 → 直接丢给模型”，这一节变成了“用户消息 → 采集环境 + 查询里程碑 → 拼装动态前缀 → 富化消息 → 再丢给模型”。

![walissh-2-4-01.png](https://article-images.zsxq.com/FphGIYjLX4XsU9CohBXkOReigFFS)

完整链路如下：

1. `AiCallNode` **拿到用户消息后，先调用** `promptService.detectAndRecordMilestone()`**，让** `MilestoneTracker` **判断这句话是不是一次纠偏/切换/完成信号。**
    
2. **接着调用** `promptService.buildEnrichedMessage()`**，由** `PromptService` **完成三件事：**
    
    - **通过** `ISshTerminalService` **在终端里执行** `uname -srm`**、**`whoami`**、**`pwd`**，采集环境信息；**
        
    - **从** `MilestoneTracker` **取出该会话最近 10 条里程碑；**
        
    - **从** `DynamicContext` **取出最近执行的命令列表。**
        
3. `DynamicPromptBuilder` **把这三类数据拼装成消息前缀，拼在原始用户消息前面，形成富化消息。**
    
4. **富化消息交给 ADK Runner 推理，模型这下就能“看到”自己在哪台机器、哪个目录、刚干过啥、用户纠过啥。**
    
5. **工具执行完成后，**`AiCallNode` **把执行的命令记录到** `DynamicContext.recentCommands`**，并把工具结果交给** `MilestoneTracker` **检测是否出现报错里程碑。**
    
6. **下一轮循环时，这些新产生的上下文又会被注入，形成“越聊越聪明”的正循环。**
    

整套设计的关键点在于：**Prompt 增强不是一次性配置，而是每轮动态生成**。环境可能变（用户 cd 到别的目录）、命令在累积、里程碑在增加，所以必须每轮都重新采集、重新拼装。

另外，`SshExecuteAdkTool` 在真正执行命令前增加了一道正则拦截，命中危险模式直接返回失败结果，命令根本不会被发往服务器。这相当于给 AI 装了一个“行为底线”。这个也是我最早使用 AI 工具所担心的事情，它会乱执行命令不。但我们实际编码，在工具里判断拦截，其实就可靠的多了。
