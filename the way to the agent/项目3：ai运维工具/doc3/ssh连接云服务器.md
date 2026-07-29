# 本章诉求
![[Pasted image 20260729172330.png]]

## **三、服务开发**

### **1. 工程结构**

首先，让我们看一下本节涉及的工程结构：

Java

```java
walissh-server/
├── walissh-server-domain/
│   └── src/main/java/cn/bugstack/ai/domain/ssh/
│       └── adapter/port/
│           └── ISshSessionPort.java          # Domain 层接口
├── walissh-server-infrastructure/
│   └── src/main/java/cn/bugstack/ai/infrastructure/
│       └── adapter/port/
│           └── SshSessionPort.java           # Infrastructure 层实现
└── walissh-server-app/
    └── src/test/java/cn/bugstack/ai/test/
        └── infrastructure/
            └── SshSessionPortManualTest.java  # 手动测试
```

这个结构体现了六边形架构的核心原则：**依赖倒置**。

- **Domain 层（**`ISshSessionPort`**）：定义"我需要什么能力"—— 连接、断开、检查状态**
    
- **Infrastructure 层（**`SshSessionPort`**）：实现"我如何提供这个能力"—— 用 JSch 来做**
    

如上图所示，Domain 层的 `ISshSessionPort` 接口就像一个"插座"🔌，而 Infrastructure 层的 `SshSessionPort` 就是那个"插头"🔌。插座不关心插头是哪个厂商生产的，只要符合标准就能用。如果将来我们要从 JSch 换成 Apache SSHD，只需要换一个"插头"，"插座"完全不用动。

> 这些内容在 AI Agent 脚手架部分和 DDD 部分，都有很多讲解，也可以补充。

### **2. Domain 层 - Port 接口定义**

首先，在 Domain 层定义 SSH 会话管理的契约：

Java

```java
package cn.bugstack.ai.domain.ssh.adapter.port;

/**
 * SSH 会话服务接口
 * 用于建立/断开 SSH 连接
 */
public interface ISshSessionPort {

    /**
     * 建立 SSH 连接
     *
     * @param connectionId 连接ID
     * @param host         主机地址
     * @param port         端口
     * @param username     用户名
     * @param password     密码
     * @param privateKey   私钥
     * @return 是否连接成功
     */
    boolean connect(String connectionId, String host, int port, String username,
                    String password, String privateKey);

    /**
     * 断开 SSH 连接
     *
     * @param connectionId 连接ID
     */
    void disconnect(String connectionId);

    /**
     * 检查是否已连接
     *
     * @param connectionId 连接ID
     * @return 是否已连接
     */
    boolean isConnected(String connectionId);
}
```

👩🏻‍🏫**敲黑板**：注意这个接口的简洁性。Domain 层只关心"能不能连"、"怎么断"、"连没连"，完全不关心底层是用 JSch、Apache SSHD 还是其他什么库实现的。这就是**关注点分离**的魅力——接口小而精，实现可替换。

三个方法，各司其职：

|**方法**|**职责**|**场景**|
|---|---|---|
|`connect`|建立连接，支持密码/密钥双认证|用户发起 SSH 连接请求|
|`disconnect`|断开连接，释放资源|用户断开连接或切换服务器|
|`isConnected`|检查连接状态|心跳检测、执行命令前校验|

### **3. Infrastructure 层 - JSch 实现**

接下来，在 Infrastructure 层实现这个接口。这里就是"真刀真枪"的 JSch 代码了：

Java

```java
package cn.bugstack.ai.infrastructure.adapter.port;

import cn.bugstack.ai.domain.ssh.adapter.port.ISshSessionPort;
import com.jcraft.jsch.JSch;
import com.jcraft.jsch.JSchException;
import com.jcraft.jsch.Session;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.concurrent.ConcurrentHashMap;

@Slf4j
@Component
public class SshSessionPort implements ISshSessionPort {

    // 会话缓存：connectionId -> Session
    private final ConcurrentHashMap<String, Session> sessions = new ConcurrentHashMap<>();
    private final JSch jsch = new JSch();

    @Override
    public boolean connect(String connectionId, String host, int port, String username,
                           String password, String privateKey) {
        // 如果已连接，先断开旧连接
        disconnect(connectionId);

        try {
            // 1. 创建会话
            Session session = jsch.getSession(username, host, port);
            session.setConfig("StrictHostKeyChecking", "no");
            session.setTimeout(30000); // 30秒超时

            // 2. 设置认证方式
            if (privateKey != null && !privateKey.isEmpty()) {
                // 私钥认证
                jsch.addIdentity(connectionId, privateKey.getBytes(), null, null);
            } else if (password != null && !password.isEmpty()) {
                // 密码认证
                session.setPassword(password);
            } else {
                log.error("SSH连接失败：未提供认证信息 connectionId={}", connectionId);
                return false;
            }

            // 3. 建立连接
            session.connect();
            sessions.put(connectionId, session);
            log.info("SSH连接成功 connectionId={} host={}:{} user={}",
                     connectionId, host, port, username);
            return true;
        } catch (JSchException e) {
            log.error("SSH连接失败 connectionId={} host={}:{} error={}",
                     connectionId, host, port, e.getMessage());
            return false;
        }
    }

    @Override
    public void disconnect(String connectionId) {
        Session session = sessions.remove(connectionId);
        if (session != null && session.isConnected()) {
            session.disconnect();
            log.info("SSH连接已断开 connectionId={}", connectionId);
        }
    }

    @Override
    public boolean isConnected(String connectionId) {
        Session session = sessions.get(connectionId);
        return session != null && session.isConnected();
    }
}
```

💡 **关键设计点解析**：

|**设计点**|**说明**|
|---|---|
|`ConcurrentHashMap`|线程安全的会话缓存，支持并发访问。一个 connectionId 对应一个 Session，复用连接|
|`disconnect(connectionId)` 前置调用|`connect` 方法开头先调用 `disconnect`，确保不会出现"旧连接未断、新连接又建"的问题|
|`StrictHostKeyChecking=no`|跳过主机密钥验证，方便测试。生产环境建议开启，防止中间人攻击|
|30秒超时|防止连接挂死，网络不可达时不会一直等待|
|双认证方式|优先私钥认证，没有私钥走密码认证，互斥使用|
|`sessions.remove`|断开时直接从缓存中移除，确保资源释放干净|

> 👩🏻‍🏫**敲黑板**：注意 `connect` 方法的第一行 `disconnect(connectionId)`。这个设计叫做"**幂等安全**"——无论调用多少次，结果都是一致的。即使你忘了先断开旧连接就再次调用 connect，也不会出现连接泄漏的问题。好的代码，就是让调用者"怎么用都不会出错"。

### **4. 手动测试 - 交互式验证**

代码写好了，怎么验证呢？我们编写一个手动测试程序，可以交互式地连接服务器并执行命令：

Java

```java
package cn.bugstack.ai.test.infrastructure;

import cn.bugstack.ai.infrastructure.adapter.port.SshSessionPort;
import com.jcraft.jsch.ChannelExec;
import com.jcraft.jsch.JSchException;
import com.jcraft.jsch.Session;
import org.junit.Assert;
import org.junit.Test;

import java.io.ByteArrayOutputStream;
import java.io.Console;
import java.nio.charset.StandardCharsets;
import java.util.Scanner;

/**
 * 手动交互式 SSH 集成测试。
 * 启动后在控制台输入密码，连接成功后可持续输入命令查看远端执行结果。
 */
public class SshSessionPortManualTest {

    /**
     * 这里的 IP、账号要换成你自己的云服务器；
     * <a href="http://618.gaga.plus/">http://618.gaga.plus/</a>
     */
    private static final String HOST = "你的云服务器IP";
    private static final int PORT = 22;
    private static final String USERNAME = "ubuntu";
    private static final String CONNECTION_ID = "manual-ssh-test";

    @Test
    public void test_connect_and_execute_commands_interactively() throws Exception {
        runInteractiveDemo();
    }

    public static void main(String[] args) throws Exception {
        runInteractiveDemo();
    }

    private static void runInteractiveDemo() throws Exception {
        SshSessionPort sshSessionPort = new SshSessionPort();
        String password = readPasswordFromConsole();

        Assert.assertTrue("密码不能为空", password != null && !password.isBlank());

        boolean connected = sshSessionPort.connect(
                CONNECTION_ID, HOST, PORT, USERNAME, password, null);
        Assert.assertTrue("SSH 连接失败，请检查 IP、账号或密码是否正确", connected);

        try {
            Session session = sshSessionPort.getSession(CONNECTION_ID);
            Assert.assertNotNull("未获取到 SSH Session", session);

            printConnectionBanner(session);
            printCommandResult(executeCommand(session, "hostname && whoami && pwd"));
            interactiveCommandLoop(session);
        } finally {
            sshSessionPort.disconnect(CONNECTION_ID);
            System.out.println("\nSSH 连接已关闭。");
        }
    }

    @SuppressWarnings("resource")
    private static String readPasswordFromConsole() {
        Console console = System.console();
        if (console != null) {
            char[] password = console.readPassword("请输入云服务器密码: ");
            return password == null ? null : new String(password);
        }
        System.out.print("请输入云服务器密码: ");
        Scanner scanner = new Scanner(System.in, StandardCharsets.UTF_8);
        return scanner.nextLine();
    }

    private static void printConnectionBanner(Session session) {
        System.out.println("\n================ SSH 连接成功 ================");
        System.out.println("Host      : " + session.getHost());
        System.out.println("Port      : " + session.getPort());
        System.out.println("User      : " + session.getUserName());
        System.out.println("ServerVer : " + session.getServerVersion());
        System.out.println("ClientVer : " + session.getClientVersion());
        System.out.println("输入命令后回车即可执行，例如: ls、ls -la");
        System.out.println("输入 exit 或 quit 结束测试");
        System.out.println("============================================");
    }

    @SuppressWarnings("resource")
    private static void interactiveCommandLoop(Session session) throws Exception {
        Scanner scanner = new Scanner(System.in, StandardCharsets.UTF_8);
        while (true) {
            System.out.print("\nssh> ");
            if (!scanner.hasNextLine()) break;
            String command = scanner.nextLine();
            if (command == null || command.isBlank()) continue;
            if ("exit".equalsIgnoreCase(command) || "quit".equalsIgnoreCase(command)) break;
            printCommandResult(executeCommand(session, command));
        }
    }

    private static CommandResult executeCommand(Session session, String command) throws Exception {
        ChannelExec channel = null;
        try {
            channel = (ChannelExec) session.openChannel("exec");
            channel.setCommand(command);
            channel.setInputStream(null);

            ByteArrayOutputStream stdout = new ByteArrayOutputStream();
            ByteArrayOutputStream stderr = new ByteArrayOutputStream();
            channel.setOutputStream(stdout);
            channel.setErrStream(stderr);
            channel.connect(10_000);

            while (!channel.isClosed()) {
                Thread.sleep(200L);
            }

            return new CommandResult(
                    command,
                    stdout.toString(StandardCharsets.UTF_8),
                    stderr.toString(StandardCharsets.UTF_8),
                    channel.getExitStatus()
            );
        } catch (JSchException e) {
            throw new IllegalStateException("执行命令失败: " + command, e);
        } finally {
            if (channel != null) channel.disconnect();
        }
    }

    private static void printCommandResult(CommandResult result) {
        System.out.println("\n$ " + result.command());
        System.out.println("exitCode: " + result.exitCode());

        if (!result.stdout().isBlank()) {
            System.out.println("[stdout]");
            System.out.print(result.stdout());
            if (!result.stdout().endsWith("\n")) System.out.println();
        }

        if (!result.stderr().isBlank()) {
            System.out.println("[stderr]");
            System.out.print(result.stderr());
            if (!result.stderr().endsWith("\n")) System.out.println();
        }
    }

    private record CommandResult(String command, String stdout, String stderr, int exitCode) {
    }
}
```

这个测试程序做了几件事：

1. **安全读取密码：优先使用** `Console.readPassword()`**（密码不回显），不可用时降级为** `Scanner`
    
2. **建立连接：通过** `SshSessionPort` **连接远程服务器**
    
3. **打印连接信息：展示服务器版本、客户端版本等详细信息**
    
4. **执行初始命令：连接成功后自动执行** `hostname && whoami && pwd`**，验证连接有效性**
    
5. **交互循环：持续接收用户输入的命令，执行并打印结果，直到输入** `exit` **或** `quit`
    
6. **优雅断开：在** `finally` **块中确保连接一定被关闭**
    

## **四、启动测试**

好，让我们实际运行一下这个测试，验证 SSH 连接的完整流程。

### **1. 准备工作**

首先确保你有一台云服务器。如果还没有，可以通过 [**http://618.gaga.plus/**](http://618.gaga.plus/) 快速购买一台。

**服务器信息**：

- **IP:** `81.70.245.73`**（请换成你自己的服务器 IP）**
    
- **用户名:** `ubuntu`**（或** `root`**）**
    
- **密码: 你的服务器登录密码**
    

### **2. 修改测试配置**

打开 `SshSessionPortManualTest.java`，修改以下常量为你的服务器信息：

Java

```java
private static final String HOST = "你的服务器IP";
private static final int PORT = 22;
private static final String USERNAME = "你的用户名";
```

### **3. 运行测试**

**方式一：JUnit 测试**

在 IDEA 中右键 `test_connect_and_execute_commands_interactively` 方法，选择 Run。

**方式二：main 方法**（推荐）

直接运行 `SshSessionPortManualTest` 的 `main` 方法。

### **4. 验证连接**

![walissh-1-3-02.png](https://article-images.zsxq.com/Fjh7AMUGbON0HmhSaZbnqV7hdxud)