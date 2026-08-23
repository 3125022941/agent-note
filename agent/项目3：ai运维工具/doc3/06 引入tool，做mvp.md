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
### **4. 装配链路全貌（DefaultArmoryFactory）**

`AgentNode` 只是装配链路中的一环。整个 Agent 的装配过程是一个**责任树**（`StrategyHandler` 链），由 `DefaultArmoryFactory` 发起：

Java

```java
DefaultArmoryFactory.armoryStrategyHandler()
  → RootNode          // 根节点，路由入口
    → AiApiNode       // 构建 OpenAiApi（baseUrl、apiKey）
      → ChatModelNode  // 构建 ChatModel（模型名、MCP工具、Skills）
        → AgentNode    // ★ 构建 LlmAgent + 注册 FunctionTool
          → AgentWorkflowNode  // 工作流编排（Loop/Parallel/Sequential）
            → RunnerNode  // 构建 InMemoryRunner + 注册 Plugin
```

每个节点干一件事，通过 `DynamicContext` 上下文对象串联数据：

|**节点**|**输入**|**输出到 DynamicContext**|
|---|---|---|
|`AiApiNode`|yml 中的 api 配置|`OpenAiApi`|
|`ChatModelNode`|OpenAiApi + 模型配置|`ChatModel`|
|`AgentNode`|ChatModel + agent 配置|`LlmAgent`（含工具）|
|`RunnerNode`|LlmAgent + plugin 配置|`InMemoryRunner`（含插件）|

最终 `RunnerNode` 把 `InMemoryRunner` 包装到 `AiAgentRegisterVO`，注册到 Spring 容器。后续 `ChatService` 通过 `agentId` 从容器中取出 `runner`，执行对话。
### **5. 运行器节点（RunnerNode）— 插件注册**

Java

```java
@Slf4j
@Service
public class RunnerNode extends AbstractArmorySupport {

    private InMemoryRunner getRunner(DynamicContext dynamicContext, 
            AiAgentConfigTableVO config, String appName) {
        
        AiAgentConfigTableVO.Module.Runner runnerConfig = config.getModule().getRunner();
        String agentName = runnerConfig.getAgentName();
        BaseAgent baseAgent = dynamicContext.getAgentGroup().get(agentName);

        // ★ 从 Spring 容器获取插件 Bean
        List<BasePlugin> plugins;
        List<String> pluginNameList = runnerConfig.getPluginNameList();
        if (null != pluginNameList && !pluginNameList.isEmpty()) {
            plugins = new ArrayList<>();
            for (String pluginName : pluginNameList) {
                BasePlugin plugin = getBean(pluginName);
                plugins.add(plugin);
            }
        } else {
            plugins = ImmutableList.of();
        }

        return new InMemoryRunner(baseAgent, appName, plugins);
    }
}
```

- **插件通过** `ssh-agent.yml` *_中的**_ `_plugin-name-list_` _**配置，*_`RunnerNode` **根据 Bean 名称从 Spring 容器获取。**
    
- **本节配置了** `myTestPlugin`**，后续可以加** `myLogPlugin`**（ADK 内置日志插件）等。**
    
- `InMemoryRunner` **是 Google ADK 的运行器，负责管理会话、调度 Agent 执行、触发插件回调。**
### **6. 插件日志（MyTestPlugin）**

`MyTestPlugin` 继承 Google ADK 的 `BasePlugin`，覆盖了 Agent 执行全生命周期的 7 个回调方法，在每个关键节点输出日志，让整个 Agent 执行过程"可见"。

Java

```java
@Slf4j
@Service("myTestPlugin")
public class MyTestPlugin extends BasePlugin {

    public MyTestPlugin() {
        super("MyTestPlugin");
    }

    // ① 用户消息进入
    @Override
    public Maybe<Content> onUserMessageCallback(InvocationContext ctx, Content userMessage) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🚀 用户输入信息 | invocationId:{} | userId:{} | content:{}",
                    ctx.invocationId(), ctx.userId(), userMessage.text());
        });
    }

    // ② Agent 启动前
    @Override
    public Maybe<Content> beforeAgentCallback(BaseAgent agent, CallbackContext ctx) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🤖 智能体启动 | agentName:{} | invocationId:{}",
                    agent.name(), ctx.invocationId());
        });
    }

    // ③ 调用 LLM 前 — 可以看到注入了哪些工具
    @Override
    public Maybe<LlmResponse> beforeModelCallback(CallbackContext ctx, LlmRequest.Builder req) {
        return Maybe.fromAction(() -> {
            LlmRequest request = req.build();
            String toolNames = request.tools().isEmpty()
                    ? "无"
                    : String.join(", ", request.tools().keySet());
            log.info("插件日志-🧠 大模型请求 | agent:{} | model:{} | 可用工具:[{}]",
                    ctx.agentName(), request.model().orElse("default"), toolNames);
        });
    }

    // ④ 调用 LLM 后 — 可以看到响应内容和 Token 消耗
    @Override
    public Maybe<LlmResponse> afterModelCallback(CallbackContext ctx, LlmResponse resp) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🧠 大模型响应 | agent:{} | turnComplete:{}",
                    ctx.agentName(), resp.turnComplete().orElse(false));
            resp.usageMetadata().ifPresent(usage -> {
                log.info("插件日志-🧠 Token 消耗 | input:{} | output:{}",
                        usage.promptTokenCount(), usage.candidatesTokenCount());
            });
        });
    }

    // ⑤ 工具调用前 — 可以看到 LLM 决定调用什么工具、传什么参数
    @Override
    public Maybe<Map<String, Object>> beforeToolCallback(BaseTool tool, 
            Map<String, Object> args, ToolContext ctx) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🔧 工具调用开始 | tool:{} | agent:{} | args:{}",
                    tool.name(), ctx.agentName(), formatArgs(args));
        });
    }

    // ⑥ 工具调用后 — 可以看到工具返回的结果
    @Override
    public Maybe<Map<String, Object>> afterToolCallback(BaseTool tool, 
            Map<String, Object> args, ToolContext ctx, Map<String, Object> result) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🔧 工具调用完成 | tool:{} | result:{}",
                    tool.name(), formatArgs(result));
        });
    }

    // ⑦ Agent 完成后
    @Override
    public Maybe<Content> afterAgentCallback(BaseAgent agent, CallbackContext ctx) {
        return Maybe.fromAction(() -> {
            log.info("插件日志-🤖 智能体完成 | agentName:{} | invocationId:{}",
                    agent.name(), ctx.invocationId());
        });
    }
}
```

7 个回调方法覆盖了 Agent 执行的**完整生命周期**：

Java

```java
用户输入 → onUserMessageCallback     ① 用户消息进入
         → beforeAgentCallback        ② Agent 启动
         → beforeModelCallback        ③ LLM 请求（含工具列表）
         → [LLM 推理]                 
         → afterModelCallback         ④ LLM 响应（含 Token 消耗）
         → beforeToolCallback         ⑤ 工具调用开始（含参数）
         → [工具执行]                 
         → afterToolCallback          ⑥ 工具调用完成（含结果）
         → [可能多轮循环 ③→⑥]         
         → afterAgentCallback         ⑦ Agent 完成
```

另外还有一个 `MyLogPlugin`，直接继承 ADK 内置的 `LoggingPlugin`，提供标准日志输出：

Java

```java
@Slf4j
@Service("myLogPlugin")
public class MyLogPlugin extends LoggingPlugin {
}
```

两个插件可以同时使用——`MyTestPlugin` 提供结构化日志（方便定位问题），`MyLogPlugin` 提供 ADK 标准日志（方便对照源码）。如果你想扩展点啥，可以在 `MyLogPlugin` 扩展下，监听你想监听的数据。
### **7. Agent 配置（ssh-agent.yml）**

Java

```java
ai:
  agent:
    config:
      tables:
        sshAgent:
          app-name: sshAgent
          agent:
            agent-id: 100000
            agent-name: SSH AI Agent
            agent-desc: SSH 智能运维助手，可执行远程命令并智能分析结果
          module:
            ai-api:
              base-url: https://apis.itedus.cn
              api-key: ${OPENAI_API_KEY}
              completions-path: v1/chat/completions
            chat-model:
              model: gpt-5.4
            agents:
              - name: sshOperator
                description: SSH 命令执行与结果分析智能体
                instruction: |
                  你是一个 SSH 智能运维助手，帮助用户在远程服务器上执行命令并智能处理结果。
                  
                  **你拥有 executeCommand 工具，必须直接调用它来执行命令。**
                  
                  禁止行为：
                  - ❌ 只用文字描述「我将执行 xxx 命令」但不实际调用工具
                  - ❌ 告诉用户「你可以运行 xxx」让用户自己执行
                  
                  正确行为：
                  - ✅ 需要执行命令时，立即调用 executeCommand 工具
                  - ✅ 调用工具后再根据结果向用户报告
                  ...
                output-key: ssh_result
            runner:
              agent-name: sshOperator
              plugin-name-list:
                - myTestPlugin
```

👩🏻‍🏫敲黑板，`instruction` 是整个 Agent 的"灵魂"——它告诉大模型"你是谁、你能做什么、你应该怎么做"。这里有几个关键点：

1. **最高优先级规则：明确告诉 LLM "必须直接调用工具"，禁止只描述不执行。因为有些模型会"偷懒"——只说"你可以运行 xxx 命令"但不实际调用 function call。**
    
2. **工作流程示例：给出"安装 docker"的完整步骤（检测系统→执行安装→验证→报告），引导 LLM 形成多步的习惯。**
    
3. **错误处理策略：告诉 LLM 遇到** `permission denied` **建议用** `sudo`**，遇到** `command not found` **建议安装软件——和工具里的** `analyzeError()` **形成双重保障。**
    
4. **安全规则：危险命令拦截、敏感信息保护——Agent 安全无。**
### **8. 对话服务（ChatService）— 终端会话绑定**

`ChatService.handleMessageStream` 是前端调用 AI 对话的入口，本节新增了 `terminalSessionId` 参数，绑定到 `ThreadLocal` 供工具使用：

Java

```java
@Override
public Flowable<Event> handleMessageStream(String agentId, String userId, 
        String sessionId, String message, String terminalSessionId) {
    
    AiAgentRegisterVO aiAgentRegisterVO = defaultArmoryFactory.getAiAgentRegisterVO(agentId);
    InMemoryRunner runner = aiAgentRegisterVO.getRunner();

    // ★ 设置终端会话ID到ThreadLocal，供工具使用
    if (terminalSessionId != null && !terminalSessionId.isEmpty()) {
        log.info("设置终端会话ID: {}", terminalSessionId);
        SshExecuteAdkTool.setCurrentTerminalSession(terminalSessionId);
    }

    Content userMsg = Content.fromParts(Part.fromText(message));
    return runner.runAsync(userId, sessionId, userMsg);
}
```

- `terminalSessionId` **是第 1-7 节终端会话的 ID，通过** `ThreadLocal` **传递给** `SshExecuteAdkTool`**。**
    
- `runner.runAsync()` **返回** `Flowable<Event>` **响应式流，前端通过 SSE（Server-Sent Events）接收流式输出。**
    
- **整个链路：前端发消息 →** `AgentServiceController.chatStream` **→** `ChatService.handleMessageStream` **→** `InMemoryRunner.runAsync` **→** `LlmAgent.runAsyncImpl` **→ ReAct 循环。**
### **9. Trigger 层（AgentServiceController）**

Java

```java
@RequestMapping(value = "chat_stream", method = RequestMethod.POST)
@Override
public ResponseBodyEmitter chatStream(@RequestBody ChatRequestDTO requestDTO) {
    ResponseBodyEmitter emitter = new ResponseBodyEmitter(3 * 60 * 1000L);
    
    String sessionId = requestDTO.getSessionId();
    if (sessionId == null || sessionId.isEmpty()) {
        sessionId = chatService.createSession(requestDTO.getAgentId(), requestDTO.getUserId());
    }

    // 传递终端会话ID，启动流式对话
    chatService.handleMessageStream(
                    requestDTO.getAgentId(),
                    requestDTO.getUserId(),
                    sessionId,
                    requestDTO.getMessage(),
                    requestDTO.getTerminalSessionId())
            .subscribe(
                    event -> emitter.send(event.stringifyContent()),
                    emitter::completeWithError,
                    emitter::complete
            );
    
    return emitter;
}
```

- `ResponseBodyEmitter` **是 Spring MVC 的流式响应接口，配合** `subscribe` **把 RxJava 的** `Flowable<Event>` **转为 HTTP SSE 流。**
    
- `ChatRequestDTO` **新增了** `terminalSessionId` **字段，前端在打开终端后把会话 ID 传过来。**
    
- **3 分钟超时保护，防止长时间无响应挂起。**

## **四、启动测试**

### **1. 测试入口（SshAgentMvpTest）**

本节提供了一个完整的 MVP 测试类 `SshAgentMvpTest`，不依赖前端，直接在控制台交互：

Java

```java
@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class SshAgentMvpTest {

    private static final String SSH_HOST = "81.70.245.73 https://618.gaga.plus - 购买优惠服务器";
    private static final int SSH_PORT = 22;
    private static final String SSH_USERNAME = "ubuntu";
    private static final String SSH_PASSWORD = "换成你的服务器密码";

    private static final String AGENT_ID = "100000";
    private static final String USER_ID = "mvp-xiaofuge";

    @Before
    public void init() {
        // 1. 创建 SSH 连接 → 2. 建立 SSH → 3. 打开终端 → 4. 创建对话会话 → 5. 绑定 ThreadLocal
        sshConnectionService.createConnection(connEntity, configEntity);
        sshConnectionService.connect(connectionId);
        TerminalSessionEntity terminal = sshTerminalService.openTerminal(connectionId, 120, 24);
        chatSessionId = chatService.createSession(AGENT_ID, USER_ID);
        SshExecuteAdkTool.setCurrentTerminalSession(terminal.getSessionId());
    }

    @Test
    public void test_ai_shell() {
        Scanner scanner = new Scanner(System.in);
        while (true) {
            System.out.print("\n你 > ");
            String input = scanner.nextLine().trim();
            if ("exit".equalsIgnoreCase(input)) break;

            SshExecuteAdkTool.setCurrentTerminalSession(terminalSessionId);
            System.out.print("AI > ");
            Flowable<Event> events = chatService.handleMessageStream(
                    AGENT_ID, USER_ID, chatSessionId, input, terminalSessionId);
            events.blockingForEach(event -> {
                String text = event.stringifyContent();
                if (!text.isEmpty()) System.out.print(text);
            });
            System.out.println();
        }
    }
}
```

### **2. 运行效果**

启动测试后，在控制台输入自然语言指令：

Java

```java
你 > 查看服务器系统信息，包括操作系统版本、CPU、内存
AI > 我来帮你查看服务器系统信息。
```

此时观察后端日志，可以看到 `MyTestPlugin` 输出的完整执行链路：

Java

```java
插件日志-🚀 用户输入信息 | invocationId:xxx | userId:mvp-xiaofuge | content:查看服务器系统信息...
插件日志-🤖 智能体启动 | agentName:sshOperator | invocationId:xxx
插件日志-🧠 大模型请求 | agent:sshOperator | model:gpt-5.4 | 可用工具:[executeCommand]
插件日志-🧠 大模型响应 | agent:sshOperator | turnComplete:false
插件日志-🔧 工具调用开始 | tool:executeCommand | args:{command=cat /etc/os-release}
插件日志-🔧 工具调用完成 | tool:executeCommand | result:{command=cat /etc/os-release, output=...}
插件日志-🧠 大模型请求 | agent:sshOperator | model:gpt-5.4 | 可用工具:[executeCommand]
插件日志-🔧 工具调用开始 | tool:executeCommand | args:{command=nproc && free -m}
插件日志-🔧 工具调用完成 | tool:executeCommand | result:{output=...}
插件日志-🧠 大模型响应 | agent:sshOperator | turnComplete:true
插件日志-🤖 智能体完成 | agentName:sshOperator
```

从日志可以清晰看到 ReAct 循环过程：

1. **第一步：LLM 推理后决定调用** `executeCommand(command="cat /etc/os-release")` **→ 工具执行 → 返回系统版本信息**
    
2. **第二步：LLM 拿到系统信息后，继续推理，决定再调用** `executeCommand(command="nproc && free -m")` **→ 工具执行 → 返回 CPU 和内存信息**
    
3. **第三步：LLM 拿到所有信息后，**`turnComplete=true`**，生成最终自然语言回复，结束循环**
    

- **验证通过后，AI Agent 能正确理解自然语言意图，自动生成并执行 Shell 命令，智能分析结果返回。**
    
- **可以尝试更多场景："检查 docker 是否安装"、"查看磁盘使用情况"、"帮我安装 nginx"等，观察 ReAct 多步循环。**
    

## **五、核心类速查**

| **类名**                   | **所属层**        | **职责**                                         |
| ------------------------ | -------------- | ---------------------------------------------- |
| `SshExecuteAdkTool`      | Domain/Tools   | SSH 命令执行工具，`@Schema` 定义参数，`ThreadLocal` 绑定终端会话 |
| `AgentNode`              | Domain/Node    | 装配节点，`FunctionTool.create()` 注册工具到 `LlmAgent`  |
| `RunnerNode`             | Domain/Node    | 装配节点，构建 `InMemoryRunner`，注册 Plugin 插件          |
| `DefaultArmoryFactory`   | Domain/Factory | 装配工厂，责任树入口，`DynamicContext` 串联数据               |
| `ChatService`            | Domain/Service | 对话服务，`handleMessageStream` 发起流式对话              |
| `MyTestPlugin`           | Domain/Plugin  | 自定义插件，7 个回调覆盖 Agent 全生命周期日志                    |
| `MyLogPlugin`            | Domain/Plugin  | 继承 ADK `LoggingPlugin`，标准日志输出                  |
| `AgentServiceController` | Trigger/HTTP   | HTTP 接口，`chatStream` 流式对话入口                    |
| `ssh-agent.yml`          | Resources      | Agent 配置，instruction、模型、插件                     |
| `SshAgentMvpTest`        | Test           | MVP 测试，控制台交互式对话                                |

> 💡 **框架源码扩展**：
> 
> - **Google ADK：**`LlmAgent`**（Agent 基类）、**`BaseLlmFlow`**（ReAct 循环引擎）、**`FunctionTool`**（工具包装）、**`BasePlugin`**（插件基类）、**`InMemoryRunner`**（运行器）**
>     
> - **Spring AI：**`ChatModel`**（模型调用）、**`OpenAiChatModel`**（OpenAI 实现）、**`ToolCallback`**（工具回调接口）、**`Prompt`**（提示词对象）**
>     
> - **RxJava：**`Flowable`**（响应式流）、**`concatMap`**（顺序转换）、**`defer`**（延迟创建）*
>