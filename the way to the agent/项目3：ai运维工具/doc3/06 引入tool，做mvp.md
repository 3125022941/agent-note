## **一、本章诉求**

实现一个最小 MVP 版本的 SSH AI Agent：基于 Google ADK（Agent Development Kit）+ Spring AI，通过 `FunctionTool` 注册 SSH 命令执行工具，让大模型能够"感知"到工具的存在并主动调用。核心内容包括：

- **Tool 工具开发：**`SshExecuteAdkTool`**——用** `@Annotations.Schema` **定义工具参数，供 LLM 识别和调用**
    
- **Agent 装配链路：**`DefaultArmoryFactory` *_责任树装配，*_`AgentNode` *_注册工具，*_`RunnerNode` **包装运行器**
    
- **ReAct 循环机制：理解** `LlmAgent.runAsyncImpl` **→** `BaseLlmFlow.run` **的多步推理-行动循环**
    
- **LLM 工具识别全链路：从** `@Schema` **注解 →** `FunctionTool.create()` **→** `FunctionDeclaration` **→ HTTP** `tools` **字段**
    
- **Plugin 插件观测：**`MyTestPlugin` **在每个关键节点输出日志，让 Agent 执行过程"可见"**
    

你可以把这个过程当成给一个"聪明的实习生"配了一把钥匙（Tool）——他知道什么时候该用钥匙开门（Function Call），开门后看到什么（Tool Response），再决定下一步做什么（ReAct Loop）。

## **二、流程设计**

如图，整个智能体 MVP 版本的核心设计；

![walissh-2-1-01.png](https://article-images.zsxq.com/FrAyHdBIv64xSiDbu1M4WWyMh82y)

### **1. ReAct 核心循环流程**

ReAct（Reasoning + Acting）是当前主流的 Agent 执行范式——大模型先"推理"（Reasoning）判断需要做什么，再"行动"（Acting）调用工具执行，拿到结果后继续推理，循环直到完成任务。

![walissh-2-1-02.png](https://article-images.zsxq.com/FjCLwfDKJ2feqZyMkVW9UJSBqyuL)

上图展示了 WaLiSSH 中 ReAct 循环的核心执行链路，对应 Google ADK 的三个关键源码类：

**①** `LlmAgent.runAsyncImpl` — 单步执行入口

当用户消息进入 Agent 后，`runAsyncImpl` 是每个"步"的起点。它调用 `llmFlow.run()` 发起一次 LLM 请求，拿到响应事件流后，通过 `concatMap` 逐个处理：保存中间输出到会话状态（`maybeSaveOutputToState`），检查是否需要暂停（`shouldPauseInvocation`），正常情况下直接透传事件。

**②** `BaseLlmFlow.run` — 多步循环控制器

这是整个 ReAct 机制的核心。`run()` 方法内部是一个递归循环：

Java

```java
run(step=0)
  → runOneStep()          // 执行一步：preprocess → callLlm → postprocess
  → .cache()              // 缓存事件流，允许多次订阅
  → concatWith(
      toList() → 判断最后一个事件:
        - finalResponse=true → Flowable.empty()  // 结束
        - endInvocation=true → Flowable.empty()  // 结束
        - 有 functionCall 且未结束 → defer(() → run(step+1))  // 递归下一步
    )
```

👩🏻‍🏫敲黑板：`concatWith` 的作用是——先把当前步的事件**全部输出给用户**（流式），输出完了再判断要不要继续下一步。用户看到的是流畅的"思考→执行→回答"过程，不会卡顿。`Flowable.defer` 保证延迟递归，不会立即执行导致爆栈。

**③** `BaseLlmFlow.runOneStep` — 单步三段式

每一步内部分三个阶段：

|**阶段**|**方法**|**职责**|
|---|---|---|
|预处理|`preprocess()`|注入 system prompt（instruction）+ 工具声明（FunctionDeclaration）|
|调用模型|`callLlm()`|构建 LlmRequest，调用 Spring AI ChatModel → HTTP 请求大模型 API|
|后处理|`postprocess()`|检查响应中是否有 function call，有则执行工具，无则返回最终文本|
### **3. LLM 工具识别与调用流程**

AI 并不是"自己发现"有工具可用——而是**框架在每次调 LLM 时，把工具的 JSON Schema 定义放在** `tools` **字段里一起发给大模型**。整条链路如下：

![walissh-2-1-03.png](https://article-images.zsxq.com/FoJLAaG8vwV4cmtUcMmCXP9nBnHL)