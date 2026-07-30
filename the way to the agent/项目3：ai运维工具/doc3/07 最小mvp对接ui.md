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