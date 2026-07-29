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