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