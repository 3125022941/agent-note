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