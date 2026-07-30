## **一、本章诉求**

本章的目标，是在 `student/walissh-server` 工程里，把上一节 trigger 层里偏重的 ReAct 执行逻辑，沉淀为一套独立的 Case 层架构。核心包括：

- **定义 ReAct Case 对外接口：抽象出** `IAIAgentReActServiceCase`，统一提供 `chat()` 与 `chatStream()` 两种对话模式。
    
- **设计 ReAct 动态上下文：通过** `DefaultReActFactory.DynamicContext` **管理会话信息、消息历史、工具调用列表、循环状态与 SSE 发射器。
    
- **拆分执行链路为 5 个节点：**`RootNode → AiCallNode → ToolCallNode → LoopDecisionNode → UserFeedbackNode`，每个节点只负责一件事。
    
- **复用结构化 SSE 事件协议：把上一节已验证可用的** `text / tool_call / tool_result / round_end / done / error` 事件发送能力，下沉到抽象基类统一复用。
    
- **实现 ReAct 终止条件控制：支持** `finish / max_steps / max_tool_calls / error / completed` 等多种 stopReason，保证循环既能持续，又能正确停止。
    
- **通过真实 SSH 测试验证链路：编写** `SshAgentReActTest`，直接连接真实服务器，验证同步对话、流式对话、工具调用、最终收口全部打通。
    

如果说上一节是“让 AI 跑起来”，这一节就是“让 AI 跑得有章法”。
## **二、流程设计**

本节完成后，后端的 ReAct 执行链路不再直接堆在 Controller，而是由一个独立的 Case 层承接。

说白了，上一节是“先跑起来”，这一节是“把跑起来的东西整理成架构”。这个动作在真实项目里特别常见：MVP 阶段先验证价值，确认链路是通的；一旦确认方向对了，马上就要做结构收敛，不然后面每加一个功能都会越来越痛苦。

![walissh-2-3-01.png](https://article-images.zsxq.com/FnTjFiVBtqiM9kctJG6C8bJgOz5W)

完整链路如下：

1. **用户提交** `ChatRequestDTO`，其中包含 `agentId / userId / sessionId / message / terminalSessionId`。
    
2. `AIAgentReActServiceCase` 创建 `DynamicContext`，准备 `ResponseBodyEmitter`，并从 `reactRootNode` 启动链路。
    
3. `RootNode` 负责初始化上下文、绑定终端会话、把用户消息追加到历史中。
    
4. `AiCallNode` 调用 ADK Runner 执行推理，处理文本流，并从 `stateDelta` **中提取工具执行结果。
    
5. **如果本轮有工具调用，则进入** `ToolCallNode`；如果无工具调用，则进入 `LoopDecisionNode`。
    
6. `LoopDecisionNode` 根据最大步数、最大工具调用次数、finish 指令、错误状态等条件判断是否继续循环。
    
7. **一旦满足终止条件，则进入** `UserFeedbackNode`，构建 `ReActResultDTO`，发送 `done` 事件并关闭 SSE。
    

整套设计的核心点，不是“多写了几个类”，而是把 **流程推进**、**状态管理**、**结果输出** 三件事彻底拆开了：

- **节点负责推进流程**
    
- `DynamicContext` 负责保存状态
    
- **抽象基类负责发送统一 SSE 事件**
## **三、服务开发**

### **1. 工程结构**

本节主要改动集中在 `student/walissh-server/walissh-server-case` 和 API / 测试模块。

如果上一节你还会觉得“代码都写在一起也能跑”，到这一节就要开始建立一个更工程化的意识：**能跑不等于结构合理**。而这一节新增的这些类，正是在把“功能代码”升级成“可维护代码”。

![walissh-2-3-02.png](https://article-images.zsxq.com/FomrmqQMcaKrg00Xp68yvGzGoqym)

本节的职责划分非常清晰：

- **API 层：定义** `ReActEventDTO`、`ReActResultDTO`，统一前后端与节点间的数据结构。
    
- **Case 接口层：定义** `IAIAgentReActServiceCase`，屏蔽底层节点实现细节。
    
- **Case 实现层：**`AIAgentReActServiceCase` 负责创建上下文、决定流式/非流式调用方式。
    
- **Case 抽象支撑层：**`AbstractAIAgentReActSupport` 提供 SSE 事件发送、ThreadLocal 绑定、Bean 路由等通用能力。
    
- **Case 工厂层：**`DefaultReActFactory.DynamicContext` 负责保存 ReAct 整个运行期的动态状态。
    
- **Case 节点层：5 个节点构成完整路由链。**
    
- **测试层：**`SshAgentReActTest` 负责跑通真实 SSH + ReAct 的完整闭环。
    

这部分架构落地以后，trigger 层就可以逐步“瘦身”，而 Case 层成为 AI 执行编排的真正承载者。
### **2. ReAct 对外接口（IAIAgentReActServiceCase）**

先看最外层抽象：

Java

```java
public interface IAIAgentReActServiceCase {
    ResponseBodyEmitter chatStream(ChatRequestDTO requestDTO);
    String chat(ChatRequestDTO requestDTO);
}
```

这个接口非常克制，只暴露两个能力：

- `chatStream()`：流式对话，走 SSE
    
- `chat()`：普通对话，同步返回字符串
    

看起来简单，但架构意义很大。

上一节里“流式 chat 怎么处理”“同步 chat 怎么处理”这些逻辑，都散在 trigger 层和 service 层之间。现在统一收口到 Case 接口，意味着：

- **trigger 层只负责 HTTP 入参出参**
    
- **Case 层统一承担执行编排**
    
- **后续如果想替换执行链，只换 Case 实现即可**
    

这就是经典的“面向行为抽象”，不是先想技术细节，而是先定义“系统对外到底提供什么能力”。
### **3. ReAct 服务实现（AIAgentReActServiceCase）**

`AIAgentReActServiceCase` 是这一节真正的“总装配入口”：

Java

```java
@Service
public class AIAgentReActServiceCase implements IAIAgentReActServiceCase {

    @Resource(name = "reactRootNode")
    private RootNode rootNode;

    @Override
    public ResponseBodyEmitter chatStream(ChatRequestDTO requestDTO) {
        ResponseBodyEmitter emitter = new ResponseBodyEmitter(3 * 60 * 1000L);
        DefaultReActFactory.DynamicContext dynamicContext = DefaultReActFactory.DynamicContext.builder()
                .emitter(emitter)
                .build();
        Thread streamThread = getThread(requestDTO, dynamicContext, emitter);
        streamThread.start();
        return emitter;
    }

    @Override
    public String chat(ChatRequestDTO requestDTO) {
        DefaultReActFactory.DynamicContext dynamicContext = DefaultReActFactory.DynamicContext.builder()
                .emitter(new ResponseBodyEmitter(60 * 1000L))
                .build();
        ReActResultDTO result = rootNode.apply(requestDTO, dynamicContext);
        return result.getContent();
    }
}
```

这里最值得注意的不是代码多少，而是它的职责边界划得非常准：

**1）它只做“会话级装配”**

- **创建** `ResponseBodyEmitter`
    
- **创建** `DynamicContext`
    
- **调用** `reactRootNode`
    

它不关心“某一步怎么解析 tool_call”，也不关心“什么时候终止循环”，这些都交给节点处理。

**2）它同时支持两种工作模式**

- **流式对话：异步线程 + SSE**
    
- **普通对话：同步执行 + 直接取最终内容**
    

这样做的好处是：**一套 ReAct 节点链，支持两种输出模式**。不需要为同步/异步各写一遍业务逻辑。

**3）它是节点链的启动器，但不是节点链的实现者**

这一点很关键。Case 层和 Node 层形成“入口-执行器”的关系：

- **Case 决定什么时候启动**
    
- **Node 决定怎么运行**
    

这才叫真正的职责分离。
### **4. 动态上下文设计（DefaultReActFactory.DynamicContext）**

ReAct 最大的特点就是“不是一次请求就结束”，而是会经历多轮：

- **用户发起问题**
    
- **模型思考**
    
- **调用工具**
    
- **获取结果**
    
- **再思考**
    
- **再决定要不要继续**
    

所以你必须有一个地方，把整条链路中的动态状态都存起来。这个角色就是 `DefaultReActFactory.DynamicContext`。

它可以看作是整个 ReAct 执行过程的“运行时大脑”。
#### **4.1 会话基本信息**

Java

```java
private String sessionId;
private String userId;
private String agentId;
private String terminalSessionId;
private ResponseBodyEmitter emitter;
```

这些字段决定了本轮对话是“谁在跟谁聊、聊的上下文是谁、命令要下发到哪个终端、结果要发到哪个 SSE 发射器”。
#### **4.2 消息历史与工具缓存**

Java

```java
private List<Map<String, Object>> messageHistory = new ArrayList<>();
private List<Map<String, Object>> currentToolCalls = new ArrayList<>();
private List<Map<String, Object>> currentToolResults = new ArrayList<>();
```

这三组数据分别对应：

- `messageHistory`：完整对话历史
    
- `currentToolCalls`：本轮 AI 打算调用哪些工具
    
- `currentToolResults`：本轮工具调用的执行结果
    

其中最重要的是 `messageHistory`。因为 ReAct 不是“当前问题单独处理”，而是要把前面的用户问题、AI 回答、工具结果一起带回下一轮，模型才能知道自己已经做过什么。
#### **4.3 循环控制状态**

Java

```java
private AtomicInteger currentStep = new AtomicInteger(0);
private int maxSteps;
private int maxToolCalls;
private int maxToolCallsPerRound;
private AtomicInteger totalToolCallCount = new AtomicInteger(0);
private AtomicInteger roundToolCallCount = new AtomicInteger(0);
```

这些字段决定了：

- **当前已经跑到第几轮**
    
- **最多能跑多少轮**
    
- **总工具调用次数上限是多少**
    
- **每一轮允许调用几次工具**
    

为什么需要这些限制？因为如果不限制，模型一旦陷入循环，就会不断试错、不断调用工具，轻则浪费 token，重则一直不返回。

所以这部分设计，本质是在给 ReAct 引擎装“保险丝”。
#### **4.4 AI 响应与结果状态**

Java

```java
private StringBuilder assistantContent = new StringBuilder();
private StringBuilder assistantReasoning = new StringBuilder();
private String lastReasoningContent;
private String stopReason;
private String errorMessage;
private ReActResultDTO result;
```

这里保存了：

- **模型已经输出的文本**
    
- **推理过程缓冲**
    
- **最终停止原因**
    
- **最终结果 DTO**
    

最终 `UserFeedbackNode` 就是从这里取出结果，封装成 `ReActResultDTO` 返回给前端或调用方。

👩🏻‍🏫敲黑板：为什么 `assistantContent` 要用 `StringBuilder`？

因为流式输出过程中，文本是一段一段拼出来的，用 `StringBuilder` 累积，既高效又自然，还方便给 SSE 的 `fullText` 直接回传累计文本。
### **5. 抽象支撑类（AbstractAIAgentReActSupport）**

如果你观察 5 个节点，会发现它们都有很多共性：

- **都要操作** `DynamicContext`
    
- **都要发 SSE 事件**
    
- **都可能要获取 Spring Bean 做下一跳**
    
- **都依赖终端会话 ThreadLocal**
    

如果每个节点都自己写一遍，那很快就会出现重复代码。于是本节把这些共性统一抽到 `AbstractAIAgentReActSupport`。

#### **5.1 上下文绑定能力**

Java

```java
protected static final Map<String, String> sessionTerminalMapping = new ConcurrentHashMap<>();
protected static final InheritableThreadLocal<String> currentTerminalSession = new InheritableThreadLocal<>();
```

这部分能力负责：

- **把** `sessionId` 和 `terminalSessionId` 建立映射
    
- **把当前终端会话绑定到 ThreadLocal**
    
- **在节点间、异步线程间尽可能传递终端会话信息**
    

这里延续了上一节“ThreadLocal + 会话级回退”的设计思路，不过 Case 层进一步把它纳入统一支撑能力里
#### **5.2 统一 SSE 事件发送**

基类里封装了以下方法：

- `sendTextEvent()`
    
- `sendToolCallEvent()`
    
- `sendToolResultEvent()`
    
- `sendRoundEndEvent()`
    
- `sendDoneEvent()`
    
- `sendErrorEvent()`
    

例如：

Java

```java
protected void sendTextEvent(ResponseBodyEmitter emitter, String content, String fullText)
protected void sendDoneEvent(ResponseBodyEmitter emitter, ReActResultDTO result)
```

好处非常直接：

- **事件结构不会在不同节点里写乱**
    
- **前端拿到的协议稳定**
    
- **节点只关心“什么时候发”，不关心“怎么拼 JSON”**
    

这就是典型的“把协议层收敛到基类”。
#### **5.3 路由与辅助解析**

基类里还封装了：

- `getBean()`：通过 BeanName 获取下一节点
    
- `parseActionString()`：兼容 JSON / Markdown JSON / DSL / answer 标签等多种 action 格式
    
- `shouldTerminate()`：统一判断是否应该终止
    

这说明本节的设计不是“只是节点拆分”，而是已经开始考虑未来扩展：

- **模型输出格式可能变化**
    
- **终止信号可能不止一种**
    
- **节点链可能继续扩展**
    

所以要把这些变化点留在公共支撑层做统一处理
### **6. 五节点拆解：把 ReAct 执行过程拆成五个节点**

这一部分是本节最核心的设计。别看只是把一坨逻辑拆成 5 个类，但背后真正的价值是：**让每个节点只做一件事**。这样以后你想替换某个节点的实现、补一个新节点、或者在某一段逻辑前后插入安全校验，都不会影响整条链路的可维护性。

从课程视角来看，你要重点抓住一句话：

> ReAct 不是一个“大方法”，而是一条“节点链”。

每个节点只负责一段流程，不相互越界。

---

#### **6.1 RootNode：初始化上下文**

`RootNode` 的职责很纯粹：

1. **从** `ChatRequestDTO` 提取参数
    
2. **绑定终端会话 ID**
    
3. **初始化** `DynamicContext`
    
4. **构造初始** `ReActResultDTO`
    
5. **把用户消息追加到 history**
    
6. **路由到** `AiCallNode`
    

代码里默认值也在这里统一定义：

Java

```java
private static final int DEFAULT_MAX_STEPS = 50;
private static final int_MAX_TOOL_CALLS_PER_ROUND = 10;
```

也就是说，RootNode 相当于 ReAct 执行链的“上下文启动器”。

它不做推理、不做工具执行，只负责把整个运行环境准备好。
#### **6.2 AiCallNode：调用模型并解析事件流**

`AiCallNode` 是 ReAct 循环最核心的节点。

它负责：

1. **根据** `agentId` 从 `DefaultArmoryFactory` 取到 `AiAgentRegisterVO`
    
2. **从中拿到** `Runner`
    
3. **绑定** `terminalSessionId` 到 `SshExecuteAdkTool`
    
4. **构造 ADK 的** `Content`
    
5. **调用** `runner.runAsync()` 获取事件流
    
6. **处理文本内容并发送** `text` 事件
    
7. **从** `event.actions().stateDelta()` 中提取工具执行结果
    
8. **生成** `tool_call` / `tool_result` 事件
    
9. **更新步数和工具调用统计**
    
10. **根据状态决定下一跳**
    

最关键的地方在这句：

Java

```java
Map<String, Object> stateDelta = actions.stateDelta();
```

为什么？因为这里正是上一节 MVP 已经验证过的设计继续被沉淀下来：

- **ADK / SpringAI 内部会自动执行工具**
    
- **你未必能Delta()` 会暴露工具执行后的状态变更
    

所以 `AiCallNode` 并不是“单纯调模型”，而是“调模型 + 解析推理过程 + 提取工具回执 + 推送 SSE”的综合节点。

它是整个节点链中信息量最大、职责最重的节点。
#### **6.3 ToolCallNode：处理工具执行结果**

很多人第一次看 ReAct，会以为“工具调用”一定是模型先输出 tool_call，再由后端手工去执行工具。实际上这节代码里已经支持了两种模式：

- **ADK 自动执行模式（当前主力）**
    
- **手动执行模式（鲁棒设计）**
    

对应代码里是这样分支的：

Java

```java
boolean adkAutoExecuted = toolResults != null && !toolResults.isEmpty();
if (adkAutoExecuted) {
    handleAdkToolResults(...);
} else {
    handleManualToolExecution(...);
}
```

当前主力模式下，ADK 已经把工具跑完了，`ToolCallNode` 的职责主要变成：

- **接收** `AiCallNode` **放到上下文里的工具调用与结果
    
- **做日志记录**
    
- **清理当前轮次工具调用标记**
    
- **决定是否回到** `AiCallNode` 继续对话
    

而在手.executeCommand()` 的能力。

这是一种非常典型的工程设计：

> 先支持当前真实跑通的主链路，同时把未来可能替换的执行路径留出扩展位。

#### **6.4 LoopDecisionNode：判断是否继续循环**

`LoopDecisionNode` 的作用，是给整条 ReAct 链路装一个“交通警察”。

它主要检查这些条件：

- **是否已经有** `stopReason`
    
- **是否达到** `maxSteps`
    
- **是否达到** `maxToolCalls`
    
- **assistant 内容里是否出现 finish 指令**
    
- **是否存在错误**
    
- **上一轮是否有工具调用**
    

其中 finish 检测还做了多种格式兼容：

- **DSL：**`finish(message=...)`
    
- **JSON：**`{"action":"finish"}`
    
- **标签：**`<answer>finish(...)</answer>`
    

如果不满足终止条件，就继续路由回 `AiCallNode`，形成真正的 ReAct 循环。

如果满足终止条件，就路由到 `UserFeedbackNode`。

这部分逻辑的价值，在于它把“什么时候停”从模型输出逻辑里独立出来，变成了**后端可控的工程规则**。

也就是说：

- **模型可以建议结束**
    
- **但真正是否结束，由后端节点判断**
#### **6.5 UserFeedbackNode：结果收口与资源清理**

最后一个节点是 `UserFeedbackNode`，它是整条链路的终点。

它负责：

1. **根据** `DynamicContext` 构建最终 `ReActResultDTO`
    
2. **发送** `done` SSE 事件
    
3. **调用** `emitter.complete()` 结束流
    
4. **清理** `sessionTerminalMapping` 与 ThreadLocal
    

最终结果里包含：

- `content`
    
- `totalSteps`
    
- `totalToolCalls`
    
- `stopReason`
    
- `toolCalls`
    
- `toolResults`
    
- **各种终止标志位**
    

所以 `UserFeedbackNode` 的价值不只是“收尾”，而是完成从“运行态上下文”到“可返回结果对象”的最终转换。

你可以把它看成 ReAct 引擎的“出站网关”。
### **7. 事件协议 DTO 设计**

为了让 Case 层、前端、测试层都能共用统一结构，本节在 API 模块定义了两个 DTO。

#### **7.1 ReActEventDTO**

Java

```java
private String event;
private String content;
private String toolCallId;
private String toolName;
private String status;
private String fullText;
private StepInfo stepInfo;
```

支持的事件类型：

|**事件**|**含义**|
|---|---|
|`text`|AI 文本片段|
|`tool_call`|工具调用开始|
|`tool_result`|工具执行结果|
|`round_end`|一轮 ReAct 结束|
|`done`|全部完成|
|`error`|错误|

这部分设计和上一节 UI 协议完全一致，但现在不再只是 trigger 临时拼装，而是正式进入 API DTO 层。

这意味着它已经从“实现细节”升级为“领域协议”。
#### **7.2 ReActResultDTO**

Java

```java
private String content;
private int totalSteps;
private int totalToolCalls;
private booleannprivate String stopReason;
private List<Map<String, Object>> toolCalls;
private List<Map<String, Object>> toolResults;
private String error;
```

这个 DTO 不是只给前端看的，它其实有三层价值：

- **给同步** `chat()` 直接返回最终结果
    
- **给** `done` 事件作为最终负载
    
- **给测试层断言 ReAct 是否按预期结束**
    

这就是为什么 DTO 设计永远不是“随便放几个字段”，而是要围绕“谁会消费这个对象”来设计。
### **8. 和上一节 MVP 版的关系**

这一节并不是推翻 2-2，而是**在 2-2 的基础上做结构升级做过：

- **SSE 事件协议**
    
- **心跳保活**
    
- **tool_call / tool_result 事件推送**
    
- **ThreadLocal 绑定与清理**
    

这些设计本身没有错，问题只是“都堆在 trigger 层里”。

所以这一节的意义，不是“再做一遍 SSE”，而是：

- **把流程编排从 Controller 中抽离**
    
- **把事件协议发送能力下沉到基类**
    
- **把循环控制独立为节点**
    
- **把运行态上下文集中到 DynamicContext**
    

也就是说：

- **2-2 解决的是：功能跑通**
    
- **2-3 解决的是：结构可维护、可扩展**
    

> 先做 MVP，验证价值（是否能跑起来）；之后再做架构收敛，降低后续成本。以及在重构后的版本里，我们可以在各个细节节点扩展功能，如后续的上下文增强意图识别等

## **四、启动测试**

### **1. 测试类位置**

本节已经提供了真实链路测试类：

Java

```java
walissh-server-app/src/test/java/cn/bugstack/ai/test/trigger/SshAgentReActTest.java
```

这个测试不是 mock，也不是假数据，而是直接连接真实 SSH 服务器验证 ReAct 流程。

### **2. 测试前准备**

你需要先把测试类里的 SSH 账号改成你自己的：

Java

```java
private static final String SSH_HOST = "你的服务器IP";
private static final int SSH_PORT = 22;
private static final String SSH_USERNAME = "你的用户名";
private static final String SSH_PASSWORD = "你的密码";
```

同时确认：

- `agentId` 对应的智能体配置已存在
    
- **你的模型 Key / Gateway 配置可用**
    
- **SSH 服务端口可连接**
    

### **3. 测试用例说明**

Java

```java
@Test
public void test_ai_shell()
```

在控制台输入自然语言：

- **查看服务器系统信息**
    
- **检查 docker 是否安装**
    
- **查看磁盘和内存使用情况**
    

AI 会通过 ReAct 链路执行命令并返回最终回答。

### **4. 验证要点**

![walissh-2-3-03.png](https://article-images.zsxq.com/FiS8IWymf3AvAp0-tzl_NlzwuPCj)

![walissh-2-3-04.png](https://article-images.zsxq.com/FoejMGKTicBKhGm6a2hwGKxcfEAd)

本节建议你重点观察以下几个点：

1. `RootNode` 是否正确初始化 `DynamicContext`
    
2. `AiCallNode` 是否能正确从 `stateDelta` 提结果
    
3. `ToolCallNode` 是否能正确处理自动执行结果
    
4. `LoopDecisionNode` 是否会在合适时机终止
    
5. `UserFeedbackNode` 是否能正确发送 `done` 并清理资源
    

如果这些都跑通，就说明这套 ReAct Case 已经形成了完整闭环。

## **五、核心类速查**

|**类/文件**|**所属层**|**职责**|
|---|---|---|
|`IAIAgentReActServiceCase`|Case 接口|定义 `chat()` / `chatStream()` 两种 ReAct 对|
|`AIAgentReActServiceCase`|Case 实现|创建 `DynamicContext`、准备 `ResponseBodyEmitter`、启动 `reactRootNode`|
|`AbstractAIAgentReActSupport`|Case 支撑|提供 ThreadLocal 绑定、SSE 事件发射、Bean 路由、终止判断等通用能力|
|`DefaultReActFactory.DynamicContext`|Case 上下文|保存会话信息、消息历史、工具结果、循环状态、最终结果|
|`RootNode`|ReAct 节点|初始化上下文、绑定终端会话、追加首条用户消息|
|`AiCallNode`|ReAct 节点|调用 ADK Runner、解析事件流、提取 stateDelta、发送 SSE 事件|
|`ToolCallNode`|ReAct 节点|处理工具执行结果，支持 ADK 自动执行与手动执行两种模式|
|`LoopDecisionNode`|ReAct 节点|判断 finish / max_steps / max_tool_calls / error 等终止条件|
|`UserFeedbackNode`|ReAct 节点|构建 `ReActResultDTO`、发送 done 事件、完成清理|
|`ReActEventDTO`|API DTO|定义 `text / tool_call / tool_result / round_end / done / error` 事件协议|
|`ReActResultDTO`|API DTO|定义最终结果结构：内容、步数、工具调用次数、终止原因等|
|`SshAgentReActTest`|App Test|真实 SSH + ReAct 完整链路测试|