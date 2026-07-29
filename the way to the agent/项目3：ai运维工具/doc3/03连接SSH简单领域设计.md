## **一、本章诉求**

运用 DDD 的领域设计思维知识，随着场景功能的逐步迭代，开始在 domain 领域层设计各个模块功能。这一节我们先要增加的是关于 SSH 连接的领域功能。

在前一节中，我们完成了 SSH 连接配置的库表设计，有了两张表 ssh_connection 和 ssh_connection_config，也把 PO、DAO、Mapper 都写好了。那么接下来，我们就要往上走一层，把这些数据库操作封装到领域层里，让业务逻辑有一个清晰的组织结构。

你可以把这个过程就是当成你自己在承接一次产品需求——产品经理说："我们需要一个 SSH 连接管理功能，能创建、查询、更新、删除连接配置，还能建立和断开 SSH 连接。"你要做的，就是用 DDD 的方式把这个需求给实现了。

> DDD 面向对象的拆分方式，会随着开发迭代，逐步让支撑于各个业务功能的方法，都被归类，聚合，以便于更好的迭代和维护。

本节课程，我们主要完成以下内容：

1. **理解 DDD 六边形架构中 Domain 层的核心定位，以及它与其他层的关系**
    
2. **掌握 Entity（实体） 和 Value Object（值对象） 的设计方法**
    
3. **学会 Service 接口与实现 的拆分方式，让业务逻辑编排有迹可循**
    
4. **理解 依赖倒置原则（DIP） 在 Repository 和 Port 接口上的落地**
    
5. **完成 SSH 连接领域服务的 全功能开发与单测验证**
    

> 👩🏻‍教书敲黑板：领域层是 DDD 的核心，它主要关注业务逻辑的设计和实现。你写的代码应该像是在描述业务规则，而不是在调数据库，数据库只是你具体的数据结构表现。

## **二、流程设计**

如图，领域层结构设计；

![walissh-1-5-01.png](https://article-images.zsxq.com/FkXinNefIrYN9AzENwm5Liy646-z)

- **首先，如果之前没做过星球里的其他关于 DDD 架构的项目，可能乍一看有点复杂。但其实主要实践几遍，就可以非常好的理解这个分层的目的了。在 DDD 架构中，领域设计是核心，都围绕实现 service 为主。之后 service 所需的对象（domain下的，实体、聚合、值对象）、adapter 适配器（port、repository）都是为了构建领域服务所产生的。**
    
- **那么，我们这一节所实现的主要内容，就是提供出 SSH 所需的系列方法内容。SSH 连接的增加改查，以及建立起 SSH 连接操作。这部分具体的方法实现不难，甚至可以说，如果目前的情况看 MVC 会更加简单。但随着功能的逐步叠加，肯定是做好房间格局，会更容易扩展。这也是 DDD 面向对象设计的魅力。**
## **三、功能实现**

### **1. 工程结构**

![walissh-1-5-02.png](https://article-images.zsxq.com/Fk_MYwrH1qipJ3NPnSw0H6NhEcP5)

- **如上，是在本节，以 domain 领域 ssh 下所添加的功能。**
    
- **注意，你可以看到 service 下，有一个 ssh connection 的场景服务，将来还要做其他的服务，那么，随着功能的实现，会有 service/connection、service/sftp 等能力的出现，通过包来做细化处理。**

### **2. 对象定义**

#### **2.1 值对象（Value Object）**

值对象是领域模型中最小的建模单元，用来描述事物的某个特征。在我们的 SSH 领域中，有两个枚举值对象：

**AuthTypeEnum — 认证类型**

Java

```java
@Getter
@AllArgsConstructor
public enum AuthTypeEnum {

    PASSWORD(1, "密码认证"),
    PRIVATE_KEY(2, "私钥认证");

    private final int code;
    private final String desc;

    public static AuthTypeEnum fromCode(int code) {
        for (AuthTypeEnum value : values()) {
            if (value.code == code) {
                return value;
            }
        }
        return PASSWORD; // 默认密码认证
    }
}
```

**ConnectionStatusEnum — 连接状态**

Java

```java
@Getter
@AllArgsConstructor
public enum ConnectionStatusEnum {

    DISCONNECTED(0, "未连接"),
    CONNECTED(1, "已连接"),
    CONNECTING(2, "连接中"),
    FAILED(3, "连接失败");

    private final int code;
    private final String desc;

    public static ConnectionStatusEnum fromCode(int code) {
        for (ConnectionStatusEnum value : values()) {
            if (value.code == code) {
                return value;
            }
        }
        return DISCONNECTED; // 默认未连接
    }
}
```

这两个枚举值对象的特点是：

- **无唯一标识：值对象靠属性值判断相等性，而不是靠 ID**
    
- **不可变：枚举天然不可变，创建后不会修改**
    
- **自带 fromCode()：方便从数据库的 tinyint 值转换为枚举**
    

> 为什么不用 0、1、2 这些魔法数字？因为枚举值对象能提供类型安全和语义清晰。你看到 AuthTypeEnum.PRIVATE_KEY 就知道是私钥认证，比看到数字 2 要直观得多。