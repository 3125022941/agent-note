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