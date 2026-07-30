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
上图展示了从 Java 注解到 HTTP 请求的完整 5 步链路：

**①** `@Schema` **注解定义工具参数**

在 `SshExecuteAdkTool.executeCommand` 方法上，用 ADK 的 `@Annotations.Schema` 注解描述参数：

Java

```java
public Map<String, Object> executeCommand(
    @Annotations.Schema(name = "command", description = "要执行的 Shell 命令，如: ls -la, apt install docker.io")
    String command) {
    // ...
}
```

这个注解告诉 ADK：这个工具有一个参数叫 `command`，类型是 `String`，用途是"执行 Shell 命令"。

**②** `FunctionTool.create()` **→ 反射生成** `FunctionDeclaration`

在 `AgentNode` 装配阶段，通过 `FunctionTool.create(sshExecuteAdkTool, "executeCommand")` 创建工具。内部通过 Java 反射读取方法签名和 `@Schema` 注解，生成等价于以下 JSON 的 `FunctionDeclaration`：

JSON

```json
{
  "name": "executeCommand",
  "description": "要执行的 Shell 命令，如: ls -la, apt install docker.io",
  "parameters": {
    "type": "object",
    "properties": {
      "command": { "type": "string", "description": "要执行的 Shell 命令..." }
    },
    "required": ["command"]
  }
}
```

**③** `BaseTool.processLlmRequest()` **— 工具声明注入请求**

在 `BaseLlmFlow.preprocess()` 中，遍历所有注册的工具，调用 `processLlmRequest()` 把 `FunctionDeclaration` 写入 `LlmRequest.config.tools`，同时把 `BaseTool` 实例存入 `LlmRequest.tools`（运行时执行用）。

**④** `MessageConverter.toLlmPrompt()` **— ADK → Spring AI 桥接**

Google ADK 和 Spring AI 是两个独立框架。`MessageConverter` 负责把 ADK 的 `LlmRequest` 转为 Spring AI 的 `Prompt` 对象，其中 `ToolConverter.convertToSpringAiTools()` 把 `FunctionDeclaration` 转为 Spring AI 的 `ToolCallback`。

**⑤ Spring AI** `ChatModel.call()` **→ HTTP 请求大模型**

最终，Spring AI 的 `ChatModel.call(prompt)` 把 `ToolCallback` 转为 OpenAI 兼容的 `tools` 字段，发送 HTTP 请求。大模型看到 `tools` 定义后，根据 system prompt 的指令 + 工具描述，决定是否调用、怎么调用，返回 function call JSON：

JSON

```json
{
  "tool_calls": [{
    "function": {
      "name": "executeCommand",
      "arguments": "{\"command\": \"cat /etc/os-release\"}"
    }
  }]
}
```

框架拦截到 function call 后，在 `postprocess()` 阶段通过 `Functions.handleFunctionCalls()` 匹配到对应的 `BaseTool`，反射调用 `SshExecuteAdkTool.executeCommand(command)`，把结果回传给 LLM，进入下一步循环。

> 💡 **扩展学习**：如果你想深入了解 Google ADK 的源码，可以关注 `com.google.adk.agents.LlmAgent`、`com.google.adk.models.BaseLlmFlow`、`com.google.adk.tools.FunctionTool` 这几个核心类。Spring AI 侧重点关注 `org.springframework.ai.chat.model.ChatModel` 和 `org.springframework.ai.tool.ToolCallback`。

## **三、服务开发**

### **1. 工程结构**

![walissh-2-1-04.png](https://article-images.zsxq.com/Ftu44Z4zH67be0YnwcRUrCsnX1Xv)

本节新增的核心文件集中在 `walissh-server-domain` 模块的 agent 领域：

- **tools/** `SshExecuteAdkTool` **— SSH 命令执行工具，**`@Schema` **注解定义参数，供 LLM 调用**
    
- **plugin/** `MyTestPlugin` **— 自定义插件，覆盖 Agent 生命周期全链路日志；**`MyLogPlugin` **继承 ADK 内置** `LoggingPlugin`
    
- **node/** `AgentNode` **— 工具注册节点，**`FunctionTool.create()` **包装工具到** `LlmAgent`
    
- **chat/** `ChatService` **— 对话服务，**`handleMessageStream` **发起流式对话并绑定终端会话**
    
- **resources/** `ssh-agent.yml` **— Agent 配置文件，定义 instruction、模型、插件**

### **2. SSH 命令执行工具（SshExecuteAdkTool）**

这是整个 MVP 的核心——一个能被大模型"看到"并"调用"的工具。

Java

```java
@Slf4j
@Service
public class SshExecuteAdkTool {

    @Resource
    private ISshTerminalService sshTerminalService;

    // 当前线程的终端会话 ID（使用 InheritableThreadLocal 支持异步线程继承）
    private static final InheritableThreadLocal<String> currentTerminalSession = new InheritableThreadLocal<>();

    public Map<String, Object> executeCommand(
            @Annotations.Schema(name = "command", description = "要执行的 Shell 命令，如: ls -la, apt install docker.io, docker --version")
            String command) {

        // 优先从 ThreadLocal 获取终端会话ID
        String terminalSessionId = currentTerminalSession.get();

        if (terminalSessionId == null || terminalSessionId.isEmpty()) {
            return Map.of(
                    "success", false,
                    "output", "未绑定 SSH 终端会话。请先打开 SSH 终端连接。",
                    "command", command
            );
        }

        try {
            log.info("SSH 执行命令: session={}, command={}", terminalSessionId, command);

            // 执行命令
            String output = sshTerminalService.executeCommand(terminalSessionId, command);

            // 分析输出，判断是否成功
            boolean success = isExecutionSuccessful(output);

            Map<String, Object> result = new java.util.HashMap<>();
            result.put("command", command);
            result.put("output", output);
            result.put("success", success);

            if (!success) {
                result.put("suggestion", analyzeError(output));
            }

            return result;

        } catch (Exception e) {
            log.error("SSH 命令执行异常: session={}, command={}", terminalSessionId, command, e);
            return Map.of(
                    "success", false,
                    "output", "命令执行异常: " + e.getMessage(),
                    "command", command
            );
        }
    }
}
```

👩🏻‍🏫敲黑板，这里有三个关键设计：

**1）**`@Annotations.Schema` **注解 — 工具的"说明书"**

这个注解是 LLM 能识别工具的起点。`name = "command"` 告诉 LLM 参数名叫 command，`description` 告诉 LLM 这个参数是干什么的。LLM 正是根据这个描述来决定"要不要调用这个工具"和"传什么参数"。

**2）**`InheritableThreadLocal` **— 跨线程传递终端会话**

为什么用 `InheritableThreadLocal` 而不是普通 `ThreadLocal`？因为 Google ADK 内部用 RxJava 响应式流，工具执行可能在子线程中触发。`InheritableThreadLocal` 保证子线程能继承父线程设置的终端会话 ID。

**3）返回** `Map<String, Object>` **— 结构化结果给 LLM**

工具返回的不是纯文本，而是包含 `success`、`output`、`suggestion` 的结构化 Map。LLM 拿到后能精确判断命令是否成功，失败时还能参考 `suggestion` 给用户建议。这比返回一坨纯文本让 LLM 自己猜要好得多。

**错误分析与建议**

工具内置了 `isExecutionSuccessful()` 和 `analyzeError()` 两个辅助方法：

Java

```java
private boolean isExecutionSuccessful(String output) {
    String lowerOutput = output.toLowerCase();
    String[] errorIndicators = {
            "command not found", "no such file or directory", "permission denied",
            "operation not permitted", "error:", "failed",
            "fatal:", "unable to", "connection refused", "network is unreachable"
    };
    for (String indicator : errorIndicators) {
        if (lowerOutput.contains(indicator)) {
            return false;
        }
    }
    return true;
}
```

当检测到 `command not found` 时，`analyzeError` 返回"命令不存在。可能原因：命令拼写错误、软件未安装..."这样的建议。LLM 拿到建议后，可能会主动尝试安装软件或修正命令——这就是 ReAct 循环中"行动后推理"的价值。

### **3. 工具注册节点（AgentNode）**

`AgentNode` 是装配链路中负责"给 Agent 配工具"的节点。

Java

```java
@Slf4j
@Service
public class AgentNode extends AbstractArmorySupport {

    @Resource
    private AgentWorkflowNode agentWorkflowNode;

    @Resource
    private SshExecuteAdkTool sshExecuteAdkTool;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, 
            DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AgentNode");

        ChatModel chatModel = dynamicContext.getChatModel();
        AiAgentConfigTableVO.Module.Agent agentConfig = ...;

        // 构建 LlmAgent
        LlmAgent.Builder builder = LlmAgent.builder()
                .name(agentConfig.getName())
                .description(agentConfig.getDescription())
                .model(new SpringAI(chatModel))
                .instruction(agentConfig.getInstruction())
                .outputKey(agentConfig.getOutputKey());

        // ★ 核心：构建 ADK 工具列表
        List<Object> adkTools = new ArrayList<>();

        // 添加 SSH 执行工具（ADK 原生 FunctionTool）
        FunctionTool sshTool = FunctionTool.create(sshExecuteAdkTool, "executeCommand");
        adkTools.add(sshTool);

        // 注册工具到 Agent
        if (!adkTools.isEmpty()) {
            builder.tools(adkTools);
        }

        LlmAgent llmAgent = builder.build();
        dynamicContext.getAgentGroup().put(agentConfig.getName(), llmAgent);

        return router(requestParameter, dynamicContext);
    }
}
```

- `FunctionTool.create(sshExecuteAdkTool, "executeCommand")` **— 这是工具注册的核心一行。Google ADK 通过反射读取** `executeCommand` **方法上的** `@Schema` **注解，生成** `FunctionDeclaration`**，包装成** `FunctionTool`**。**
    
- `builder.tools(adkTools)` **— 把工具列表注册到** `LlmAgent`**。后续每次调 LLM 时，这些工具的声明会作为** `tools` **字段发送给大模型。**
    
- **这里也可以提炼到配置文件——目前先硬编码，后续可以通过** `ssh-agent.yml` **配置动态注册多个工具。**
