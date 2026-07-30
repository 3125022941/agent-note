## **一、本章诉求**

实现 SSH 终端的核心交互能力：打开终端会话、输入命令、读取输出、调整窗口大小、断连检测与重连。涉及后端终端会话管理（Domain + Infrastructure）和前端 xterm.js 集成（TerminalPanel 改造）。

你可以把这个过程就是当成你自己在承接一次产品需求——用户说"我要在 Web 终端里敲命令"，你需要设计从后端 Shell 通道到前端渲染的完整链路。

## **二、流程设计**

如图，从前端 xterm.js 到后端 JSch Shell 通道的完整数据流；

![walissh-1-7-01.png|697](https://article-images.zsxq.com/FsDrOHtVooLJXrIPZiBE-pGqh_n7)

- **整个数据流分两条路径：输入路径和输出路径。**
    
- **输入路径：用户在 xterm.js 里敲键盘 →** `onData` **事件拿到输入字符 → 写入缓冲（10ms 批量合并）→ 调用** `POST /terminal/write` **发到后端 → 后端写入 JSch Shell 的** `OutputStream` **→ 远程 Shell 收到字符并执行。**
    
- **输出路径：远程 Shell 产生输出 → 后台读取线程持续从 JSch** `InputStream` **读取 → 写入** `StringBuilder` **缓冲区 → 前端每 50ms 调用** `GET /terminal/read` **轮询 → 拿到输出后** `terminal.write()` **渲染到 xterm.js。**
    
- **👩🏻‍🏫敲黑板：这里没有用 WebSocket，而是用 HTTP 轮询。为什么？因为 WaLiSSH 是 Tauri 桌面应用，前后端都在本地，网络延迟极低，50ms 的轮询间隔对终端操作来说完全够用，实现也更简单。**

## **三、服务开发**

### **1. 工程结构**

![walissh-1-7-02.png](https://article-images.zsxq.com/FvAM8AdvAThKtbuskrU2jd6_bf6U)

- **后端新增了终端会话的完整 DDD 分层：API 层定义 DTO 和接口契约，Domain 层定义** `ISshTerminalService` **领域服务和** `ITerminalSessionPort` **端口接口，Infrastructure 层通过** `TerminalSessionPort` **实现 JSch Shell 通道管理，Trigger 层通过** `SshTerminalController` **对外暴露 HTTP 接口。**
    
- **前端新增了** `api/terminal.ts` **终端 API 对接，以及大幅改造了** `TerminalPanel.tsx`**——从之前的静态欢迎信息变成真正可交互的终端。**

### **2. 后端接口设计（walissh-server）**

#### **2.1 终端 API 接口**

终端的接口和之前 SSH 连接管理的 CRUD 接口不太一样，它是一组**会话式**的操作——打开、读、写、调整大小、关闭。这就像打电话：先拨号（open），然后双向通话（read/write），最后挂断（close）。

Java

```java
public interface ISshTerminalService {

    /** 打开终端会话 */
    Response<TerminalOpenResponseDTO> openTerminal(TerminalOpenRequestDTO requestDTO);

    /** 执行命令（整行模式） */
    Response<TerminalExecResponseDTO> execCommand(TerminalExecRequestDTO requestDTO);

    /** 写入原始输入（按键、粘贴等） */
    Response<Void> writeToTerminal(TerminalWriteRequestDTO requestDTO);

    /** 读取终端输出 */
    Response<TerminalReadResponseDTO> readFromTerminal(String sessionId);

    /** 调整终端窗口大小 */
    Response<Void> resizeTerminal(TerminalResizeRequestDTO requestDTO);

    /** 关闭终端会话 */
    Response<Void> closeTerminal(String sessionId);
}
```

这里有两个写入接口——`execCommand` 和 `writeToTerminal`，区别在于：

|**接口**|**模式**|**场景**|
|---|---|---|
|`execCommand`|整行模式|AI 代理执行命令时使用，发一行完整的命令|
|`writeToTerminal`|逐字节模式|用户交互输入时使用，每次按键都发|

👩🏻‍🏫敲黑板：为什么需要逐字节模式？因为终端交互不是"敲完一整行命令再发送"的，像方向键上下翻历史、Tab 补全、Ctrl+C 中断——这些都是单个字符事件，必须立即发到 Shell 才能响应。如果等用户敲完回车再发，这些交互就全废了。

#### **2.2 领域服务**

领域服务 `SshTerminalService` 负责终端会话的生命周期管理，核心逻辑如下：

Java

```java
@Slf4j
@Service
public class SshTerminalService implements ISshTerminalService {

    private final ISshSessionPort sshSessionService;
    private final ITerminalSessionPort terminalSessionService;

    /** 会话ID → 终端会话实体 映射 */
    private final Map<String, TerminalSessionEntity> sessionCache = new ConcurrentHashMap<>();

    @Override
    public TerminalSessionEntity openTerminal(String connectionId, int cols, int rows) {
        // 1. 检查 SSH 连接是否已建立
        if (!sshSessionService.isConnected(connectionId)) {
            throw new IllegalStateException("SSH连接未建立，请先连接");
        }

        // 2. 清理同一 connectionId 的旧会话
        sessionCache.entrySet().removeIf(entry -> 
            connectionId.equals(entry.getValue().getConnectionId()));

        // 3. 通过基础设施层打开终端会话
        String sessionId = terminalSessionService.openTerminal(connectionId, cols, rows);

        // 4. 创建并缓存会话实体
        TerminalSessionEntity entity = TerminalSessionEntity.builder()
                .sessionId(sessionId)
                .connectionId(connectionId)
                .cols(cols).rows(rows)
                .status(1)
                .createdAt(LocalDateTime.now())
                .build();

        sessionCache.put(sessionId, entity);
        return entity;
    }
    
    // readTerminal / writeTerminal / resizeTerminal / closeTerminal ...
}
```

- `ConcurrentHashMap` **缓存会话实体，sessionId 作为 key。后续的 read/write/resize 都通过 sessionId 查找对应的会话。**
    
- **打开终端前，先检查 SSH 连接是否已建立——没有连接就开终端，等于没通电话就想说话，显然不行。**
    
- **同一个 connectionId 只允许一个终端会话——开新的之前先清理旧的，避免 Shell 通道冲突。**

#### **2.3 基础设施层实现（TerminalSessionPort）**

这是整个终端功能最核心的部分——通过 JSch 打开 Shell 通道，并管理输入输出流。

![walissh-1-7-03.png](https://article-images.zsxq.com/FrLdKq_QBQ7k9ZzUEcerK0GQzFSb)

上图展示了 `TerminalSessionPort` 的核心结构：每个终端会话对应一个 JSch `ChannelShell`，后台线程持续从 `InputStream` 读取 Shell 输出到 `StringBuilder` 缓冲区，前端轮询时直接从缓冲区取数据。

关键实现点：

**1) 打开 Shell 通道**

Java

```java
ChannelShell channel = (ChannelShell) session.openChannel("shell");
channel.setPty(true);                           // 启用伪终端
channel.setPtySize(cols, rows, 480, 640);       // 设置终端尺寸
channel.connect(5000);                          // 5秒连接超时
```

- `setPty(true)` **是必须的——没有 PTY 的话，Shell 不会输出 prompt，也不会处理 Tab 补全、方向键等交互。**
    
- `setPtySize` **设置终端的列数和行数，以及像素宽高（480×640 是默认值，实际显示由 xterm.js 的 CSS 控制）。**
    

**2) 后台输出读取线程**

Java

```java
private void startOutputReader(String sessionId, InputStream in) {
    readerAlive.put(sessionId, true);
    Thread reader = new Thread(() -> {
        byte[] buf = new byte[4096];
        try {
            int len;
            while ((len = in.read(buf)) != -1) {
                String text = new String(buf, 0, len, StandardCharsets.UTF_8);
                StringBuilder buffer = outputBuffers.get(sessionId);
                if (buffer != null) {
                    synchronized (buffer) {
                        buffer.append(text);
                    }
                }
            }
            // in.read() 返回 -1，说明 Shell Channel EOF
            log.warn("终端 Shell Channel EOF sessionId={}", sessionId);
        } catch (IOException e) {
            // 处理断连 ...
        } finally {
            readerAlive.put(sessionId, false);
        }
    }, "terminal-reader-" + sessionId);
    reader.setDaemon(true);
    reader.start();
}
```

- **这是一个守护线程，持续从 JSch 的** `InputStream` **读取 Shell 输出，追加到** `StringBuilder` **缓冲区。**
    
- `in.read()` **是阻塞的，有数据就返回，没数据就等着。当 Shell 通道关闭时返回 -1，线程退出。**
    
- `synchronized (buffer)` **保证读取和消费（前端轮询取走数据时的** `buffer.setLength(0)`**）不会并发冲突。**
    

**3) 读取缓冲区（非阻塞）**

Java

```java
@Override
public String read(String sessionId) {
    StringBuilder buffer = outputBuffers.get(sessionId);
    synchronized (buffer) {
        if (buffer.isEmpty()) return "";
        String output = buffer.toString();
        buffer.setLength(0);   // 清空缓冲区，避免重复发送
        return output;
    }
}
```

- **前端每次轮询调用** `read`**，直接取走缓冲区当前所有内容并清空。这是"消费一次"的模式——取走就没了，不会重复发送。**
    
- **如果缓冲区为空，返回空字符串，前端不做任何渲染。这样 50ms 一次的轮询在没有输出时几乎零开销。**

#### **2.4 终端会话实体**

Java

```java
@Data
@Builder
@AllArgsConstructor
@NoArgsConstructor
public class TerminalSessionEntity {
    /** 会话ID */
    private String sessionId;
    /** SSH连接ID */
    private String connectionId;
    /** 终端列数 */
    private int cols;
    /** 终端行数 */
    private int rows;
    /** 通道ID (JSch Channel ID) */
    private String channelId;
    /** 创建时间 */
    private LocalDateTime createdAt;
    /** 最后活跃时间 */
    private LocalDateTime lastActiveAt;
    /** 会话状态: 0-未激活, 1-活跃, 2-已关闭 */
    private int status;

    /** 校验会话是否有效 */
    public boolean isActive() {
        return status == 1 && sessionId != null && !sessionId.isBlank();
    }

    /** 更新最后活跃时间 */
    public void touch() {
        this.lastActiveAt = LocalDateTime.now();
    }
}
```

- `touch()` **方法在每次 write/read 时调用，更新最后活跃时间。后续可以做会话超时清理——比如 30 分钟没有操作的会话自动关闭。**
    
- `isActive()` **校验会话有效性，read/write 之前先校验，避免操作已关闭的会话。**
- 

### **3. 前端终端集成（walissh-client）**

这节前端的核心任务是：把 xterm.js 和后端终端 API 打通，实现真正的远程终端交互。

#### **3.1 终端 API 对接（terminal.ts）**

Java

```java
const BASE = '/api/v1/ssh/terminal'

/** 打开终端会话 */
export function openTerminal(payload: TerminalOpenPayload) {
  return post<TerminalOpenResponse>(`${BASE}/open`, payload)
}

/** 写入原始输入到终端（逐字节模式） */
export function writeInput(payload: TerminalWritePayload) {
  return post<void>(`${BASE}/write`, payload)
}

/** 读取终端缓冲输出（轮询模式） */
export function readOutput(sessionId: string) {
  return get<TerminalReadResponse>(`${BASE}/read`, { sessionId })
}

/** 调整终端大小 */
export function resizeTerminal(payload: TerminalResizePayload) {
  return post<void>(`${BASE}/resize`, payload)
}

/** 关闭终端会话 */
export function closeTerminal(sessionId: string) {
  return post<void>(`${BASE}/close`, undefined, { sessionId })
}
```

- **和上一节的** `sshConnection.ts` **一样，这里也是把后端接口一一映射成 TypeScript 函数。**
    
- `TerminalOpenPayload` *_包含**_ `_connectionId_`_**、*_`cols`**、**`rows`**，打开终端时告诉后端用哪个 SSH 连接、初始窗口多大。**
    
- `TerminalOpenResponse` **返回** `sessionId`**（后续所有操作的凭证）和** `initialOutput`**（Shell 启动时的 MOTD + prompt）。**

#### **3.2 TerminalPanel 终端面板改造**

这是本节最核心的组件改造，从之前的静态欢迎信息，变成真正可交互的远程终端。

**核心设计决策：**

|**问题**|**方案**|**原因**|
|---|---|---|
|多连接终端如何管理？|`Map<connectionId, ConnectionTerminalState>`|每个连接独立 Terminal 实例，切换时保留日志|
|终端切换时如何避免闪烁？|`visibility:hidden` 代替 `display:none`|visibility 不改变尺寸，xterm canvas 不重建|
|如何减少输入网络请求？|10ms 输入缓冲 + 批量发送|减少网络往返，快速打字时不卡顿|
|如何检测连接断开？|3 次轮询错误 + 后端断连标记|网络抖动容忍，真断连快速感知|
|终端大小调整如何去重？|缓存上次发送的 cols/rows|避免重复 resize 导致 Shell 重绘 prompt|

**1) 打开终端会话**

Java

```java
const openTerminalSession = useCallback(async (connectionId: string) => {
  // 创建 xterm 实例
  const term = createTerminalInstance()
  const fitAddon = new FitAddon()
  term.loadAddon(fitAddon)

  // 创建独立的 DOM 容器，position:absolute 堆叠
  const container = document.createElement('div')
  container.style.cssText = 'position:absolute;top:0;left:0;right:0;bottom:24px;padding:8px;overflow:hidden;'
  wrapperRef.current.appendChild(container)

  term.open(container)
  fitAddon.fit()

  // 调用后端 API 打开终端
  const res = await openTerminal({ connectionId, cols: term.cols, rows: term.rows })
  const { sessionId, initialOutput } = res.data!

  // 显示初始输出（MOTD + prompt）
  if (initialOutput) {
    term.write(initialOutput)
  }

  // 监听用户输入 → 10ms 缓冲批量发送
  state.onDataDisposable = term.onData((data) => {
    if (!state.inputBuffer) {
      state.inputBuffer = []
      state.inputFlushTimer = setTimeout(() => {
        const input = state.inputBuffer!.join('')
        writeInput({ sessionId, input })
        state.inputBuffer = null
      }, 10)
    }
    state.inputBuffer.push(data)
  })

  // 启动输出轮询
  startPolling(state)
}, [])
```

👩🏻‍🏫敲黑板，这里有三个关键细节：

1. **初始输出（initialOutput）：打开终端时，后端会等 Shell 的 MOTD（Message of the Day）和 prompt 积累完，一次性返回给前端。这样前端打开终端就能看到完整的欢迎信息，不会出现"有时显示有时不显示"的时序问题。**
    
2. **输入缓冲：用户快速打字时，**`onData` **事件每个字符触发一次。如果每次都发 HTTP 请求，敲** `ls -la` **就要发 6 次请求。10ms 缓冲把相邻字符合并成一次请求，大幅减少网络开销。**
    
3. **DOM 容器堆叠：多个连接的终端容器用** `position:absolute` **堆叠在同一个 wrapper 里，通过** `visibility` **切换显示。这样切换连接时不会卸载 DOM，xterm 的 canvas 不需要重建，日志也完整保留。**

**2) 输出轮询**

Java

```java
const startPolling = useCallback((state: ConnectionTerminalState) => {
  const sessionId = state.session!.sessionId
  let errorCount = 0

  state.pollTimer = setInterval(async () => {
    try {
      const res = await readOutput(sessionId)

      if (res.code === '0000') {
        errorCount = 0
        if (res.data?.output) {
          const output = res.data.output
          // 检测后端断连标记
          if (output.includes('[连接已断开]')) {
            markDisconnected(state, '连接已断开')
            return
          }
          state.terminal.write(output)
        }
        return
      }

      // 会话不存在 → 立即断开
      if (res.code === 'ILLEGAL_PARAMETER' && res.info?.includes('不存在')) {
        markDisconnected(state, '会话已失效')
        return
      }

      // 其他错误 → 累计计数
      errorCount++
      if (errorCount >= 3) {
        markDisconnected(state, '连接异常')
      }
    } catch {
      errorCount++
      if (errorCount >= 3) {
        markDisconnected(state, '网络异常')
      }
    }
  }, 50)  // 50ms 轮询间隔
}, [])
```

- **50ms 轮询间隔——人眼感知延迟的阈值大约是 100ms，50ms 的间隔让终端操作感觉"跟手"。**
    
- **三次错误阈值——不是一次失败就判定断连，网络抖动时容忍偶尔的超时，但连续三次失败就说明真断了。**
    
- **后端断连标记——当 JSch Shell 通道关闭时，后端的** `read()` **方法会返回** `[连接已断开]` **标记，前端检测到后立即断开，不需要等三次轮询失败。**

**3) 终端切换（visibility 方案）**

Java

```java
useEffect(() => {
  terminalStates.current.forEach((state, connId) => {
    const isActive = connId === currentConnectionId
    state.container.style.visibility = isActive ? 'visible' : 'hidden'
    state.container.style.zIndex = isActive ? '1' : '0'
    // 活跃终端：聚焦，确保键盘输入立即生效
    if (isActive && state.session && !state.disconnected) {
      requestAnimationFrame(() => state.terminal.focus())
    }
  })
}, [currentConnectionId])
```

- `visibility:hidden` *_而不是**_ `_display:none_`_**——这是关键！*_`display:none` *_会让元素的尺寸归零，xterm 的 canvas 被销毁，恢复时需要重建，导致闪烁和 Shell 重绘 prompt。*_`visibility:hidden` **只是不显示，元素尺寸不变，canvas 保持原样。**
    
- **切换到活跃终端时** `terminal.focus()`**，确保键盘输入立即生效，不需要先点一下终端区域。**

#### **3.3 心跳检测（connectionStore.ts）**

新增了心跳检测机制，定期检查已连接的 SSH 状态：

Java

```java
startHeartbeat: () => {
  heartbeatTimer = setInterval(async () => {
    const activeConns = get().connections.filter(c => c.status === ConnectionStatus.CONNECTED)
    for (const conn of activeConns) {
      try {
        const res = await sshApi.getConnection(conn.id)
        if (res.data?.status !== conn.status) {
          // 后端状态变了，同步到前端
          set(s => ({
            connections: s.connections.map(c =>
              c.id === conn.id ? { ...c, status: res.data!.status } : c
            )
          }))
        }
      } catch {
        // 网络异常：标记为失败
        set(s => ({
          connections: s.connections.map(c =>
            c.id === conn.id ? { ...c, status: ConnectionStatus.FAILED } : c
          )
        }))
      }
    }
  }, 10000)  // 10秒检测一次
}
```

- **每 10 秒检测一次已连接的 SSH 状态。如果后端返回的状态和前端不一致，就同步更新。**
    
- **网络异常时标记为** `FAILED`**（红色），告诉用户连接出了问题。这是"兜底"机制——即使轮询检测不到断连（比如后端服务重启），心跳也能发现。**

#### **3.4 左侧栏点击自动连接（LeftSidebar.tsx）**

小优化：点击未连接的服务器时，自动发起 SSH 连接，不需要先选中再点"连接"按钮。

Java

```java
onClick={async () => {
  selectConnection(conn.id)
  // 未连接状态下点击，自动发起 SSH 连接
  if (conn.status === ConnectionStatus.DISCONNECTED) {
    setConnectingId(conn.id)
    await connect(conn.id)
    setConnectingId(null)
  }
}}
```

- **这是一种"快捷操作"的设计——用户点击服务器名称，就自动连接并打开终端，减少操作步骤。就像你双击一个 SSH 配置，它就自动连上了。**

## **四、启动测试**

### **1. 启动后端服务**

![walissh-1-7-04.png](https://article-images.zsxq.com/Fg1BJ78ElbPlDUQgi348FSaKN49B)

后端启动后，可以看到 `SshTerminalController` 注册了 `/api/v1/ssh/terminal` 下的 6 个接口。

### **2. 启动前端开发服务器**

纯文本

```plaintext
fuzhengwei@fuzhengweideMacBook-Pro-2 walissh-client % npm run tauri dev
```

- **直接通过** `npm run tauri dev` **或者** `start-dev.sh/bat` **来启动。**
    

### **3. 测试验证**

1. **连接服务器：左侧栏点击一个 SSH 服务器 → 自动发起连接 → 终端面板显示"正在连接..."**
    
2. **终端交互：连接成功后，终端面板显示 Shell 的 MOTD 和 prompt → 输入** `ls -la` **回车 → 看到文件列表输出**
    
3. **多连接切换：连接第二台服务器 → 切换回第一台 → 日志保留，不需要重新连接**
    
4. **窗口调整：拖动窗口边缘 → 终端自动调整列数和行数 → Shell prompt 跟着换行**
    
5. **断连检测：关闭后端服务 → 终端显示"连接已断开" → 底部出现"重新连接"按钮**
    
6. **重连操作：点击"重新连接" → 旧终端清空 → 重新打开 Shell 通道**
    

![walissh-1-7-05.png](https://article-images.zsxq.com/Fm5MPpZyhcqM-zX6BL_5ZNHK6K3F)

- **验证通过后，可以在终端面板中正常执行远程命令，体验和本地终端基本一致。**
    
- **可以尝试在多验证一些命令，之后进行迭代开发，补充各类细节。**