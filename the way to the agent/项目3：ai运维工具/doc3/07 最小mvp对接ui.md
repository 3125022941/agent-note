## **一、本章诉求**

完成 AI Agent 的前后端 UI 对接，让用户可以在右侧面板与智能体对话，AI 自动调用 SSH 终端执行命令并流式返回分析结果。核心内容包括：

- **SSE 事件协议设计：把 ADK 的** `Flowable<Event>` **事件流，转为前端可区分的结构化 JSON 事件（text / tool_call / tool_result / done / error），让 UI 能分别渲染"AI 说的话"和"工具干的事"。**
    
- **AI 命令同步执行：新增** `executeCommandAndWait`**——上一节 AI 执行命令是"写入后立刻读"，输出可能还没回来；本节改为"写入后阻塞等待 Shell prompt 重新出现"，拿到完整输出再返回给 LLM。**
    
- **线程安全的会话传递：**`ThreadLocal` **在线程池场景下会失效，新增会话级变量回退，保证工具一定能拿到终端会话 ID。**
    
- **前端流式对接：新增** `api/agent.ts`**，用 fetch** `ReadableStream` *_逐行解析 SSE 事件；*_`agentStore` *_从"模拟回复"改为真实流式发送；*_`RightSidebar` **增加智能体选择器、连接状态提示、停止生成按钮。**
    

你可以把这个过程当成给一辆已经发动起来的车"装方向盘和仪表盘"——发动机（Agent）上一节已经点火，这节要让驾驶员（用户）能控制方向（发消息）、看到仪表（工具执行过程）。
## **二、流程设计**

如图，本节 UI 对接后的完整数据流；

![walissh-2-2-01.png](https://article-images.zsxq.com/FnVykPzBedWjkXMKDa7TSngOeOdi)

整个链路分为用户发起和AI反馈；

- **用户消息 → LLM 推理 → 决定调用** `executeCommand` **→** `SshExecuteAdkTool` **从 ThreadLocal（或会话级变量）拿到** `terminalSessionId` **→** `TerminalSessionPort.executeCommandAndWait` **写入命令并阻塞等待 Shell 输出完成 → 返回清理后的结果给 LLM。**
    
- `chatStream` **把 ADK 事件流逐条转为结构化 JSON → 通过** `ResponseBodyEmitter` **以 SSE 方式推送 → 前端** `ReadableStream` **逐行读取解析 → 按事件类型更新 UI（text 流式追加到对话框、tool_call/tool_result 展示工具执行过程）。**
## **三、服务开发**

### **1. 工程结构**

![walissh-2-2-02.png](https://article-images.zsxq.com/FtVESj_b8grcTvFB-I_qWCPmRQU-)

本节改动包括前后端：

- **后端：**`AgentServiceController.chatStream` *_从"裸转发 ADK 事件"改造为"结构化 SSE 事件流"；*_`TerminalSessionPort` *_新增**_ `_executeCommandAndWait_` _**同步等待执行；*_`SshExecuteAdkTool` **增加会话级回退变量。**
    
- **前端：新增** `api/agent.ts`**（Agent API 对接层），**`agentStore` *_从模拟数据改为真实流式对接，*_`RightSidebar` *_从静态面板改为可交互 AI 对话框，*_`connectionStore` **新增** `terminalSessions` **映射打通"终端会话"和"AI 对话"。**
    

> 完善后后端接口，前端由 AI IDE（[walicode.xiaofuge.cn](http://walicode.xiaofuge.cn/) 负责对接）

### **2. SSE 结构化事件流（AgentServiceController）**

上一节的 `chatStream` 是把 ADK 事件 `stringifyContent()` 后直接推给前端——前端收到的就是一坨纯文本，分不出哪句是 AI 说的、哪段是命令输出。本节改造为**结构化 JSON 事件流**。

Java

```java
@RequestMapping(value = "chat_stream", method = RequestMethod.POST)
@Override
public ResponseBodyEmitter chatStream(@RequestBody ChatRequestDTO requestDTO) {
    // 1. 会话准备：没有 sessionId 先创建
    String sessionId = requestDTO.getSessionId();
    if (sessionId == null || sessionId.isEmpty()) {
        sessionId = chatService.createSession(requestDTO.getAgentId(), requestDTO.getUserId());
    }

    // 2. 创建 SSE 发射器（10 分钟超时，AI + SSH 命令执行可能较久）
    ResponseBodyEmitter emitter = new ResponseBodyEmitter(10 * 60 * 1000L);

    // 3. 绑定终端会话（核心！工具从这里取 terminalSessionId）
    String terminalSessionId = requestDTO.getTerminalSessionId();
    if (terminalSessionId != null && !terminalSessionId.isEmpty()) {
        SshExecuteAdkTool.setCurrentTerminalSession(terminalSessionId);      // ThreadLocal
        sshExecuteAdkTool.setSessionTerminalSessionId(terminalSessionId);    // 会话级回退
    }

    // 4. 异步线程执行，避免阻塞 HTTP 线程
    new Thread(() -> {
        // 心跳保活：每 15 秒发一行 SSE 注释，防止浏览器/代理超时断开
        Thread heartbeatThread = ...; // ": heartbeat\n\n"

        try {
            Flowable<Event> events = chatService.handleMessageStream(
                    requestDTO.getAgentId(), requestDTO.getUserId(),
                    sessionId, requestDTO.getMessage(), terminalSessionId);

            StringBuilder textAccumulator = new StringBuilder();

            events.blockingForEach(event -> {
                // ① 文本事件：AI 的回复内容
                String eventText = event.stringifyContent();
                if (!eventText.isBlank()) {
                    textAccumulator.append(eventText);
                    emitter.send(toJson(Map.of(
                        "event", "text",
                        "content", eventText,
                        "fullText", textAccumulator.toString())) + "\n");
                }

                // ② 工具事件：从 stateDelta 检测工具执行结果
                EventActions actions = event.actions();
                if (actions != null && actions.stateDelta() != null) {
                    for (var entry : actions.stateDelta().entrySet()) {
                        // 发送 tool_call 事件
                        emitter.send(toJson(Map.of(
                            "event", "tool_call",
                            "toolCallId", "call_" + entry.getKey(),
                            "toolName", "executeCommand",
                            "status", "success")) + "\n");
                        // 发送 tool_result 事件（SSH 命令输出）
                        emitter.send(toJson(Map.of(
                            "event", "tool_result",
                            "toolCallId", "call_" + entry.getKey(),
                            "content", resultContent,
                            "status", "success")) + "\n");
                    }
                }
            });

            // ③ 完成事件
            emitter.send(toJson(Map.of("event", "done",
                "content", textAccumulator.toString())) + "\n");
            emitter.complete();
        } finally {
            // 清理 ThreadLocal 和会话级变量
            SshExecuteAdkTool.clearCurrentTerminalSession();
        }
    }, "mvp-stream-" + sessionId).start();

    return emitter;
}
```

👩🏻‍🏫敲黑板，这里有四个关键设计：

**1）为什么要定义事件协议？**

ADK 的事件是给"框架"看的，不是给"UI"看的。前端要渲染"AI 正在说话"和"AI 正在执行命令"两种完全不同的 UI 形态，就必须有类型区分。本节定义了 5 种事件：

|**事件**|**含义**|**前端处理**|
|---|---|---|
|`text`|AI 输出的文本片段|流式追加/替换到最后一条助手消息|
|`tool_call`|AI 决定调用工具|可选：展示"正在执行 xxx"的气泡|
|`tool_result`|工具执行结果（SSH 输出）|可选：展示命令输出面板|
|`done`|本轮对话结束|关闭 loading 状态|
|`error`|异常|展示错误提示|

**2）**`fullText` **字段是干什么的？**

流式输出时，前端如果只做"追加"，网络分包可能导致重复片段。后端每次把**累计完整文本**一起发过来，前端直接整体替换，彻底避免重复。这是流式 UI 的常用技巧——"追加省流量，替换防重复"，两者结合最稳。

**3）工具结果从哪拿？——** `stateDelta`

ADK 的工具执行结果会写入会话状态（`outputKey: ssh_result`），通过 `event.actions().stateDelta()` 暴露。Controller 遍历 stateDelta 的非空条目，生成 `tool_call` + `tool_result` 事件对。

**4）为什么需要心跳线程？**

AI 执行 SSH 命令可能几十秒没有事件输出。浏览器和反向代理（nginx）对 SSE 连接有 idle 超时（通常 60 秒），长时间没数据就断开。每 15 秒发一行 SSE 注释（`: heartbeat`），让连接"活着"，但不影响前端 JSON 解析（前端跳过非 JSON 行）。
### **3. AI 命令同步执行（TerminalSessionPort）**

这是本节后端最核心的改动。上一节 `SshTerminalService.executeCommand` 是 `write + read` 两步——写完立刻读，问题是 **Shell 命令输出是异步的**，`ls -la` 可能 50ms 出结果，`apt update` 可能 10 秒。立刻读大概率读到空或半截输出，LLM 拿到错误数据就开始"一本正经地胡说八道"。

本节新增 `executeCommandAndWait`（这个是必须加的，不加前端拿不到执行结果）：**写入命令 → 阻塞等待输出稳定 → 清理后返回**。

#### **3.1 双缓冲区设计**

Java

```java
/** sessionId -> 未读输出缓冲区（前端轮询消费） */
private final Map<String, StringBuilder> outputBuffers = new ConcurrentHashMap<>();

/** sessionId -> AI命令执行的独立缓冲区（不受前端轮询影响） */
private final Map<String, StringBuilder> aiCommandBuffers = new ConcurrentHashMap<>();

/** sessionId -> 是否正在执行AI命令 */
private final Map<String, Boolean> aiCommandMode = new ConcurrentHashMap<>();
```

为什么要两套缓冲区？因为前端终端面板还在 50ms 轮询 `read()`，它会"抢走"缓冲区数据——AI 这边等半天，输出全被前端读走了。双缓冲区后：

YAML

```yaml
正常模式：reader 线程 → outputBuffers（前端轮询消费）
AI 模式：reader 线程 → aiCommandBuffers（executeCommandAndWait 消费）
                   ↘ outputBuffers（同时写一份，前端能看到命令回显）
```

后台读取线程按模式分流：

Java

```java
while ((len = in.read(buf)) != -1) {
    String text = new String(buf, 0, len, StandardCharsets.UTF_8);
    if (Boolean.TRUE.equals(aiCommandMode.get(sessionId))) {
        // AI 命令模式：写独立缓冲区 + notifyAll 唤醒等待线程
        synchronized (aiBuffer) {
            aiBuffer.append(text);
            aiBuffer.notifyAll();
        }
        // 同时写前端缓冲区，让用户在终端里也能看到 AI 执行了什么
        synchronized (frontBuffer) { frontBuffer.append(text); }
    } else {
        // 正常模式：只写前端缓冲区
        synchronized (buffer) { buffer.append(text); }
    }
}
```

注意这里 AI 模式下**两个缓冲区都写**——独立缓冲区给 AI 拿结果，前端缓冲区让终端面板实时回显。这样用户在左侧终端能亲眼看到 AI 敲了 `df -h`、输出了什么，体验上"AI 真的在操作我的服务器"，而不是黑盒。
#### **3.2 等待输出稳定**

Java

```java
@Override
public String executeCommandAndWait(String sessionId, String command, long timeoutMs) {
    StringBuilder aiBuffer = aiCommandBuffers.computeIfAbsent(sessionId, k -> new StringBuilder());

    // 1. 切换到 AI 命令模式，drain 残余数据
    aiCommandMode.put(sessionId, true);
    synchronized (aiBuffer) { aiBuffer.setLength(0); }

    try {
        // 2. 写入命令 + 换行符
        out.write((command + "\n").getBytes(StandardCharsets.UTF_8));
        out.flush();

        // 3. 等待输出稳定：连续 3 次无新数据 + 检测到 prompt
        long deadline = System.currentTimeMillis() + timeoutMs;
        int stableCount = 0;
        while (System.currentTimeMillis() < deadline) {
            synchronized (aiBuffer) {
                if (aiBuffer.length() == 0) {
                    aiBuffer.wait(100);  // 最多等 100ms，有数据 notifyAll 唤醒
                }
                stableCount = aiBuffer.length() > 0 ? 0 : stableCount + 1;
            }
            if (stableCount >= 3) {
                String output = aiBuffer.toString();
                if (containsPrompt(output)) break;          // 检测到 $ / # prompt，完成
                if (stableCount >= 9) break;                 // 稳定很久没 prompt，也完成
            }
        }

        // 4. 收集结果并清理（去回显、去 prompt、去 ANSI）
        String result = aiBuffer.toString();
        return cleanCommandOutput(result, command);
    } finally {
        aiCommandMode.put(sessionId, false);  // 切回正常模式
    }
}
```

核心判断逻辑是"**输出稳定 + prompt 出现**"：

- **稳定计数：连续 3 次（每次 100ms）没有新数据，认为输出告一段落。**
    
- **prompt 检测：检查输出末尾 50 个字符是否有** `$` **、**`#` **、**`%` **——Shell 执行完命令会重新显示 prompt，这是最可靠的"命令结束"信号。**
    
- **兜底超时：有些命令（如** `top`**）持续输出不结束，稳定计数到 9 次或总超时 30 秒强制返回。**
#### **3.3 输出清理**

Shell 原始输出很"脏"：第一行是命令回显（`df -h`）、末尾是新的 prompt 行、中间还夹着 ANSI 颜色控制符。`cleanCommandOutput` 负责清洗：

Java

```java
private String cleanCommandOutput(String output, String command) {
    // 1. 去 ANSI 转义序列：\u001b[0;32m 这类颜色码
    String cleaned = output.replaceAll("\u001b\\[[0-9;]*[a-zA-Z]", "");
    cleaned = cleaned.replace("\r", "");

    // 2. 按行过滤
    for (String line : cleaned.split("\n")) {
        if (isCommandEcho(line, command)) continue;   // 跳过命令回显行
        if (isPromptLine(line)) continue;              // 跳过 prompt 行
        resultLines.add(line);
    }
    return String.join("\n", resultLines).trim();
}
```

`isPromptLine` 用正则匹配 `ubuntu@VM-0-7-ubuntu:~$` 这种标准 prompt 格式。清理后的输出才是干净的结果，喂给 LLM 不会干扰它的判断。
### **4. ThreadLocal 失效的会话级回退（SshExecuteAdkTool）**

上一节用 `InheritableThreadLocal` 传递终端会话 ID，但实战中还是会丢——ADK 的 RxJava 线程池复用线程，任务可能调度到一个"不是从主线程继承"的线程上，`InheritableThreadLocal` 也拿不到值。

本节的解法是加一层**会话级变量**回退：

Java

```java
/** 当前会话级终端会话ID（由 Controller 设置，优先级低于 ThreadLocal） */
private static volatile String sessionTerminalSessionId;

public Map<String, Object> executeCommand(String command) {
    // 优先 ThreadLocal
    String terminalSessionId = currentTerminalSession.get();

    // ThreadLocal 为空 → 回退到会话级变量
    if (terminalSessionId == null || terminalSessionId.isEmpty()) {
        terminalSessionId = sessionTerminalSessionId;
    }
    // ...
}
```

Controller 层在请求进来时**双写**（ThreadLocal + 会话级变量），请求结束时**双清**。这样无论工具在哪个线程执行，都能拿到终端会话。

👩🏻‍🏫敲黑板：`volatile` 保证了多线程下的可见性。这是"防御性设计"——理想情况 ThreadLocal 够用，但响应式框架的线程调度是黑盒，留一层回退兜底，属于工程架构中提到的鲁棒设计。这部分可以打开工程代码细看。
### **5. 前端 Agent API 对接（api/agent.ts）**

前端新增 `api/agent.ts`，三个核心函数：

Java

```java
/** 查询智能体列表 */
export async function queryAgentList(): Promise<AgentConfig[]> {
  const res = await fetch(`${getBaseUrl()}/api/v1/query_ai_agent_config_list`)
  // ... 返回 AgentConfig[]（agentId / agentName / agentDesc）
}

/** 创建后端对话会话 */
export async function createSession(agentId: string, userId: string): Promise<string> {
  // POST /api/v1/create_session → 返回 sessionId
}

/** 流式对话：fetch ReadableStream 逐行解析 SSE 事件 */
export async function chatStream(
  payload: ChatStreamPayload,
  onEvent: (event: SSEEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${getBaseUrl()}/api/v1/chat_stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal: controller.signal,
  })

  const reader = res.body!.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // 按换行分割，每行一个 JSON 事件；最后不完整的一段留在 buffer
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed) continue
      try {
        onEvent(JSON.parse(trimmed))   // 解析成功 → 回调业务层
      } catch { /* 心跳等非 JSON 行，跳过 */ }
    }
  }
}
```

👩🏻‍🏫敲黑板，两个细节：

**1）为什么不用 EventSource？**

浏览器原生 `EventSource` 只支持 GET 请求，而我们 `chat_stream` 是 POST（带 message 请求体）。所以用 `fetch + ReadableStream` 手动解析流——先拿 `reader`，循环 `read()` 拿到 `Uint8Array`，`TextDecoder` 转字符串，按行分割解析 JSON。这是处理 POST 流式接口的标准姿势。

**2）buffer 为什么要"留一段"？**

TCP 流不保证一次 `read()` 正好是一行完整 JSON——可能半行就来了。所以每次 `split('\n')` 后，`pop()` 出最后一段（可能不完整）留在 buffer，等下一段数据拼上再解析。这就是经典的"粘包/拆包"处理。

另外 `chatStream` 还做了 10 分钟超时控制（`AbortController + setTimeout`），并支持外部 signal 转发——用户点"停止生成"时，前端 abort 请求，后端 SSE 发送失败自动断开。