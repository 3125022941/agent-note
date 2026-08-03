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
## **三、服务开发**

### **1. 工程结构**

本节改动主要集中在 `walissh-server-domain` 的 `prompt` 包（新增）和 `walissh-server-case` 的 ReAct 节点（增强）。

![walissh-2-4-02.png](https://article-images.zsxq.com/FkZuxWnUVqA00pXQbiAfpBXNwISr)

职责划分如下：

- **值对象层：**`PromptContextVO`**、**`MilestoneVO` **定义动态上下文的数据结构。**
    
- **领域服务接口层：**`IPromptService` **收口所有 Prompt 相关能力。**
    
- **领域服务实现层：**`PromptService` **组合环境采集、里程碑查询、前缀构建。**
    
- **动态构建组件：**`DynamicPromptBuilder` **负责把上下文拼成结构化文本。**
    
- **里程碑追踪组件：**`MilestoneTracker` **负责关键事件的识别与缓存。**
    
- **Case 层：**`AiCallNode` **在每轮调用前注入动态上下文，工具执行后记录命令与里程碑。**
    
- **工具层：**`SshExecuteAdkTool` **增加危险命令拦截。**
    

注意一个分层细节：`IPromptService` 放在 `domain/agent/service` 根包下，而实现类 `PromptService` 和内部组件 `DynamicPromptBuilder`、`MilestoneTracker` 放在 `service/prompt` 子包。这是有意为之——**接口对外、实现藏内**，Case 层只能看到接口，看不到内部组件，后续想换实现（比如里程碑改用向量检索）也不会影响调用方。

### **2. 上下文值对象设计**

先把“动态上下文到底装什么”定义清楚。

#### **2.1 PromptContextVO：动态上下文容器**

JavaScript

```javascript
@Data
@Builder
public class PromptContextVO {

    private String serverInfo;        // 服务器信息（预留）
    private String osInfo;            // 操作系统信息，如 Linux 5.15.0 x86_64
    private String currentUser;       // 当前登录用户，如 ubuntu
    private String currentDirectory;  // 当前工作目录，如 /opt/app

    private List<String> recentCommands;        // 最近执行的命令
    private List<MilestoneVO> milestoneVOS;     // 关键事件（里程碑）
}
```

这个 VO 把动态上下文分成了三类：

- **环境信息：回答“我在哪”——哪台机器、什么系统、哪个用户、哪个目录。**
    
- **最近命令：回答“我刚干了啥”——避免模型重复执行相同命令。**
    
- **里程碑事件：回答“发生过什么重要的事”——用户纠过偏、报过错、换过任务。**
    

‍🏫敲黑板：为什么不直接把这三个 List 散着传，而要包一个 VO？

因为上下文的内容是会演进的。今天你需要 OS 和目录，明天你可能要加“当前 git 分支”“docker 是否运行”“CPU 负载”。如果散着传参，每加一个字段就要改一遍方法签名；包成 VO 后，加字段只动 VO 自己，调用方无感。这就是值对象在 DDD 里的经典用法——**用对象收敛变化点**。

#### **2.2 MilestoneVO：里程碑事件**

TypeScript

```typescript
@Data
@Builder
public class MilestoneVO {

    private Type type;      // 事件类型
    private String content; // 事件内容（截断保存）
    private long timestamp; // 发生时间

    public enum Type {
        TASK_CHANGE,        // 任务切换：用户说“换个思路”
        TASK_COMPLETE,      // 任务完成：用户说“搞定了”
        USER_CORRECTION,    // 用户纠偏：用户说“不对/不要”
        ERROR,              // 工具执行报错
        DECISION,           // 重要决策（预留）
        FILE_SWITCH         // 文件切换（预留）
    }
}
```

里程碑（Milestone）这个概念借鉴于自动驾驶和 Agent 领域的“关键帧”思想：长对话里大部分内容都是噪音，真正影响后续决策的是那几个转折点——用户纠偏了、任务变了、执行报错了。把这些转折点单独拎出来标记，模型每轮都能看到“这一路踩过的坑”，就不会重蹈覆辙。

### **3. 动态 Prompt 构建器（DynamicPromptBuilder）**

`DynamicPromptBuilder` 负责把 `PromptContextVO` 翻译成模型能看懂的文本。它提供两种构建方式：

- `build()`**：把动态内容追加到 system instruction 后面（适合能改系统提示词的场景）。**
    
- `buildMessagePrefix()`**：把动态内容构建成用户消息前缀（当前使用的方式）。**
    

为什么当前用前缀方式？因为 ADK Runner 的 system instruction 在 Agent 装配阶段就固定了，运行期改不了。而用户消息是每轮重新构造的，把动态上下文拼在消息前面，是“不动装配、只动消息”的最小侵入方案。

核心代码：

TypeScript

```typescript
public String buildMessagePrefix(PromptContextVO ctx) {
    if (ctx == null) return "";

    StringBuilder sb = new StringBuilder();
    boolean hasContent = false;

    // [系统环境]
    if (!isEmpty(ctx.getOsInfo()) || !isEmpty(ctx.getCurrentUser()) || ...) {
        sb.append("[系统环境]\n");
        sb.append("系统: ").append(ctx.getOsInfo()).append("\n");
        sb.append("用户: ").append(ctx.getCurrentUser()).append("\n");
        sb.append("目录: ").append(ctx.getCurrentDirectory()).append("\n");
        hasContent = true;
    }

    // [最近执行的命令]
    if (ctx.getRecentCommands() != null && !ctx.getRecentCommands().isEmpty()) {
        sb.append("\n[最近执行的命令]\n");
        for (String cmd : ctx.getRecentCommands()) {
            sb.append("- ").append(cmd).append("\n");
        }
        hasContent = true;
    }

    // [关键事件]
    if (ctx.getMilestoneVOS() != null && !ctx.getMilestoneVOS().isEmpty()) {
        sb.append("\n[关键事件]\n");
        for (MilestoneVO m : ctx.getMilestoneVOS()) {
            sb.append("- [").append(m.getType().name()).append("] ")
              .append(m.getContent()).append("\n");
        }
        hasContent = true;
    }

    return hasContent ? sb.toString() : "";
}
```

最终拼出来的富化消息长这样：

TypeScript

```typescript
[系统环境]
系统: Linux 5.15.0-91-generic x86_64
用户: ubuntu
目录: /opt/app

[最近执行的命令]
- cat /etc/os-release
- docker --version

[关键事件]
- [ERROR] docker: command not found
- [USER_CORRECTION] 不对，不要用 apt，用官方脚本安装

---
帮我安装 docker
```

你看，模型拿到这条消息，瞬间就清楚了：我在一台 Ubuntu 的 `/opt/app` 目录下，docker 还没装（command not found），用户明确要求用官方脚本。它还会傻乎乎地 `apt install docker.io` 吗？大概率不会了。

另外注意一个细节：三类上下文都是“有才拼、没有不拼”（`hasContent` 判断）。第一轮对话时没有任何历史，前缀为空，直接发原始消息，不会给模型塞一堆空标题浪费 token。

### **4. 里程碑追踪器（MilestoneTracker）**

`MilestoneTracker` 是本节最有“智能体味道”的组件——它让系统具备了**从对话流中自动提取关键事件**的能力。

TypeScript

```typescript
@Component
public class MilestoneTracker {

    private static final int MAX_MILESTONES = 50;
    private final Map<String, LinkedList<MilestoneVO>> milestones = new ConcurrentHashMap<>();

    public void detectAndRecord(String sessionId, String role, String content) {
        MilestoneVO.Type type = null;

        if ("user".equals(role)) {
            if (matches(content, "不对|不是这样|改一下|换个思路|换种方式|错了")) {
                type = MilestoneVO.Type.TASK_CHANGE;
            } else if (matches(content, "完成了|搞定|结束|好了")) {
                type = MilestoneVO.Type.TASK_COMPLETE;
            } else if (matches(content, "不要|停|别")) {
                type = MilestoneVO.Type.USER_CORRECTION;
            }
        }

        if ("tool".equals(role)) {
            if (matches(content, "(?i)error|failed|exception|permission denied|not found|refused")) {
                type = MilestoneVO.Type.ERROR;
            }
        }

        if (type != null) {
            push(sessionId, MilestoneVO.builder()
                    .type(type)
                    .content(truncate(content, 200))
                    .timestamp(System.currentTimeMillis())
                    .build());
        }
    }
}
```

设计上有几个点值得说道：

**1）按角色分别识别**

- **用户消息：识别纠偏（“不对”）、切换（“换个思路”）、完成（“搞定”）。**
    
- **工具结果：识别报错（error / failed / permission denied）。**
    

为什么分开？因为同一个词在不同角色里含义完全不同。用户说“错了”是纠偏，工具输出“error”是执行失败，得分开对待。

**2）会话级隔离 + 容量上限**

TypeScript

```typescript
private final Map<String, LinkedList<MilestoneVO>> milestones = new ConcurrentHashMap<>();
```

里程碑按 `sessionId` 隔离存储，每个会话最多保留 50 条（`MAX_MILESTONES`），超出后淘汰最老的。这样既保证了多用户并发不串数据，又防止长对话把内存撑爆。

**3）基于正则的轻量实现，而非模型调用**

有伙伴可能会问：为什么不用模型来识别关键事件？答案很简单——**成本和延迟**。每轮对话都调一次模型做事件识别，token 开销翻倍、响应延迟增加。而正则匹配是毫秒级、零成本的，对于“对不对”“报错没”这类模式明确的场景，正则的准确率已经足够。这就是工程上的权衡：**确定性问题用确定性方案，别动不动就把模型当万能药**。后面章节还有意图识别，没法更准的识别用户诉求，也会调用模型来处理。

### **5. Prompt 领域服务收口（IPromptService / PromptService）**

现在有了 `DynamicPromptBuilder` 和 `MilestoneTracker` 两个组件，再加上环境采集需要用到 `ISshTerminalService`，如果让 `AiCallNode` 直接组合这三个依赖，Case 层就会和 domain 内部组件产生耦合。所以本节用 `IPromptService` 做了一层收口：

TypeScript

```typescript
public interface IPromptService {

    /** 检测并记录里程碑事件（用户纠偏、任务切换、错误等） */
    void detectAndRecordMilestone(String sessionId, String role, String content);

    /** 构建注入了动态上下文的用户消息 */
    String buildEnrichedMessage(String userMessage, String sessionId,
                                String terminalSessionId, List<String> recentCommands);

    /** 清除指定会话的里程碑记录 */
    void clearMilestones(String sessionId);
}
```

接口只暴露三个行为，Case 层完全不需要知道背后有 Builder、Tracker、TerminalService 这些东西。

实现类 `PromptService` 的核心逻辑在环境采集：

JavaScript

```javascript
private PromptContextVO buildPromptContext(String sessionId, String terminalSessionId,
                                           List<String> recentCommands) {
    String osInfo = "";
    String currentUser = "";
    String currentDirectory = "";

    if (terminalSessionId != null && !terminalSessionId.isEmpty()) {
        try {
            osInfo = sshTerminalService.executeCommand(terminalSessionId, "uname -srm").trim();
        } catch (Exception e) { log.debug("获取 OS 信息失败: {}", e.getMessage()); }
        try {
            currentUser = sshTerminalService.executeCommand(terminalSessionId, "whoami").trim();
        } catch (Exception e) { log.debug("获取用户信息失败: {}", e.getMessage()); }
        try {
            currentDirectory = sshTerminalService.executeCommand(terminalSessionId, "pwd").trim();
        } catch (Exception e) { log.debug("获取工作目录失败: {}", e.getMessage()); }
    }

    List<MilestoneVO> milestoneVOS = milestoneTracker.getRecent(sessionId, 10);

    return PromptContextVO.builder()
            .osInfo(osInfo)
            .currentUser(currentUser)
            .currentDirectory(currentDirectory)
            .recentCommands(recentCommands)
            .milestoneVOS(milestoneVOS)
            .build();
}
```

这里有两个工程细节要注意：

**1）每条采集命令都独立 try-catch**

环境采集是“锦上添花”，不是“必需成功”。哪怕 `uname` 失败了（比如会话刚好断开），也不能让整个对话流程挂掉。所以每条命令独立捕获异常，失败就留空，`DynamicPromptBuilder` 会自动跳过空字段。

**2）复用现有终端通道采集，而不是新建连接**

`uname`、`whoami`、`pwd` 这三条命令是直接在当前 SSH 终端会话里执行的，复用的是项目已有的 `ISshTerminalService` 能力，零额外成本。这也体现了一个设计原则：**上下文采集要“就地取材”，优先复用已有通道**。

### **6. AiCallNode 改造：每轮注入动态上下文**

这是把前面所有组件串起来的关键一环。`AiCallNode` 相比上一节，主要改了三处。

#### **6.1 调用前：构建富化消息**

TypeScript

```typescript
// 5. 构建动态上下文并注入用户消息
String enrichedMessage = buildEnrichedMessage(lastUserMessage, dynamicContext);

// 6. 构建用户消息
Content userContent = Content.builder()
        .role("user")
        .parts(Part.builder().text(enrichedMessage).build())
        .build();
```

`buildEnrichedMessage()` 内部做了两件事：

TypeScript

```typescript
private String buildEnrichedMessage(String userMessage, DynamicContext dynamicContext) {
    // 1. 记录用户消息的里程碑（检测是不是纠偏/切换/完成）
    promptService.detectAndRecordMilestone(dynamicContext.getSessionId(), "user", userMessage);

    // 2. 委托领域服务构建富化消息
    return promptService.buildEnrichedMessage(
            userMessage,
            dynamicContext.getSessionId(),
            dynamicContext.getTerminalSessionId(),
            dynamicContext.getRecentCommands()
    );
}
```

注意这里的顺序：**先记录本轮用户消息的里程碑，再构建消息**。这样如果用户这轮说了“不对，换个方式”，这条纠偏会立刻被记录，并且马上注入到本轮的 `[关键事件]` 里，模型当轮就能感知到。

#### **6.2 工具执行后：记录命令与里程碑**

TypeScript

```typescript
// 记录执行的命令到上下文
if ("executeCommand".equals(toolName) && !resultContent.isEmpty()) {
    recordExecutedCommand(dynamicContext, resultContent);
}

// 记录里程碑（工具结果）
promptService.detectAndRecordMilestone(
        dynamicContext.getSessionId(), "tool", resultContent);
```

工具每执行一次，就把命令塞进 `DynamicContext.recentCommands`（容量 20 条，超出淘汰最老），同时把工具结果交给 `MilestoneTracker` 检测是否报错。下一轮循环时，这些新数据就会被注入——**模型的“记忆”就是这样一轮一轮累积起来的**。

#### **6.3 DynamicContext 扩展：recentCommands**

TypeScript

```typescript
/** 最近执行的命令记录（用于注入到动态 Prompt 中） */
@Builder.Default
private List<String> recentCommands = new ArrayList<>();

public void addRecentCommand(String command) {
    if (command == null || command.trim().isEmpty()) return;
    recentCommands.add(command.trim());
    while (recentCommands.size() > 20) {
        recentCommands.remove(0);
    }
}
```

这里延续了上一节的设计思路：**DynamicContext 是 ReAct 运行期的“大脑”**，所有跨轮次需要携带的状态都放这里。`recentCommands` 和 `messageHistory` 的区别在于：`messageHistory` 是完整对话记录（给模型做上下文），`recentCommands` 是提炼后的命令清单（给动态 Prompt 用），一个求全、一个求精。

### **7. 危险命令拦截：给 AI 装上行为底线**

最后一个改动在 `SshExecuteAdkTool`。AI 操作服务器最大的风险，就是模型可能生成毁灭性命令。本节在执行前加了一道正则拦截：

TypeScript

```typescript
private static final Pattern DANGEROUS_PATTERN = Pattern.compile(
        "\\b(rm\\s+-rf\\s+/|dd\\s+if=|mkfs\\.|:\\(\\)\\s*\\{|>\\s*/dev/sd|chmod\\s+-R\\s+777\\s+/)\\b",
        Pattern.CASE_INSENSITIVE
);

// 危险命令检测
if (DANGEROUS_PATTERN.matcher(command).find()) {
    return Map.of(
            "success", false,
            "output", "⚠️ 危险命令被拦截: " + command + "\n该命令可能导致系统损坏或数据丢失。如确需执行，请手动在终端操作。",
            "command", command
    );
}
```

拦截清单覆盖了最经典的几类“自杀命令”：

- `rm -rf /`**：删根目录**
    
- `dd if=`**：磁盘覆写**
    
- `mkfs.`**：格式化文件系统**
    
- `:(){ :|:& };:`**：fork 炸弹**
    
- `> /dev/sd*`**：直接写磁盘设备**
    
- `chmod -R 777 /`**：根目录权限全开**
    

注意拦截后的返回设计：不是抛异常，而是返回 `success=false` 的结构化结果。这样模型会通过 `tool_result` 看到“命令被拦截了”，它就会知道“这条路走不通”，转而向用户说明情况或换个安全方案——**拦截结果本身也成为了模型决策的上下文**。

有同学可能会问：正则能挡住所有危险命令吗？当然不能，混淆写法多的是。但这道防线兜住的是“最常见、最致命”的那几类，属于**用最低成本挡住最高频风险**。真正完整的方案是后续加“命令审批节点”（人工确认后才执行高危命令），这正是上一节留的扩展位。

## **四、启动测试**

### **1. 测试方式**

本节没有新增独立测试类，直接复用上一节的真实链路测试：

JavaScript

```javascript
walissh-server-app/src/test/java/cn/bugstack/ai/test/trigger/SshAgentReActTest.java
```

### **2. 验证要点**

启动测试后，重点观察以下几个现象，确认动态 Prompt 生效：

**1）日志中出现消息富化记录**

TypeScript

```typescript
注入动态上下文后消息长度: 8 -> 217
里程碑记录: sessionId=xxx, type=ERROR, content=docker: command not found...
```

原始消息只有 8 个字，注入后变成 217 个字，多出来的就是动态前缀。

**2）模型行为发生可见变化**

- **让它安装软件，它会先“知道”当前是什么系统（因为前缀里有** `uname` **结果），直接给出适配命令，而不是先执行** `cat /etc/os-release` **试探。**
    
- **你中途说“不对，换个方式”，下一轮它的回答会体现出“知道被纠偏了”。**
    
- **同一轮任务里，它不会重复执行已经执行过的命令（因为前缀里有** `[最近执行的命令]`**）。**
    

**3）危险命令被拦截**

让 AI “清理一下根目录不需要的文件”，如果模型生成 `rm -rf /xxx` 命中拦截模式，终端里会看到：

TypeScript

```typescript
⚠️ 危险命令被拦截: rm -rf /
该命令可能导致系统损坏或数据丢失。如确需执行，请手动在终端操作。
```

![walissh-2-4-03.png](https://article-images.zsxq.com/FmKZIakyIb8hdKDp2iFDF9skelM8)

## **五、核心类速查**

|**类/文件**|**所属层**|**职责**|
|---|---|---|
|`PromptContextVO`|Domain 值对象|承载动态上下文：环境信息、最近命令、里程碑事件|
|`MilestoneVO`|Domain 值对象|定义里程碑事件：类型（纠偏/切换/完成/报错）、内容、时间戳|
|`IPromptService`|Domain 接口|收口 Prompt 能力：里程碑记录、消息富化、里程碑清理|
|`PromptService`|Domain 实现|组合环境采集（uname/whoami/pwd）、里程碑查询、前缀构建|
|`DynamicPromptBuilder`|Domain 组件|把上下文拼装成 `[系统环境]`/`[最近执行的命令]`/`[关键事件]` 结构化前缀|
|`MilestoneTracker`|Domain 组件|基于正则识别关键事件，按会话缓存（上限 50 条）|
|`AiCallNode`（增强）|Case 节点|每轮调用前注入富化消息，工具执行后记录命令与里程碑|
|`DynamicContext`（扩展）|Case 上下文|新增 `recentCommands`（容量 20），支撑跨轮命令记忆|
|`SshExecuteAdkTool`（增强）|Domain 工具|新增危险命令正则拦截，命中直接返回失败结果|

## **六、读者作业**

- **简单作业：在测试类里发起一段多轮对话（比如先让 AI 查看系统信息，再说“不对，我要看的是磁盘”），打开 DEBUG 日志，把每一轮注入的完整富化消息（含** `[系统环境]`**、**`[最近执行的命令]`**、**`[关键事件]`**）截图整理出来，观察上下文是如何一轮一轮累积的。把这些学习的内容在课程目录下点【写作业】，完成后，把你的作业链接放到本节的评论区。**
    
- **复杂作业：**`MilestoneTracker` **目前用正则识别关键事件，规则是写死的。尝试把它改造成“规则可配置”：把用户纠偏词、完成词、错误词抽到配置文件（如 ssh-agent.yml）中，支持不重启服务动态加载。**
    

![](https://articles.zsxq.com/assets_dweb/logo@1x.png)

知识星球