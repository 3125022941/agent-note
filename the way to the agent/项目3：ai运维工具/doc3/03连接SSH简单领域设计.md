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

#### **2.2 实体（Entity）**

实体和值对象最大的区别是：**实体有唯一标识（connectionId），有生命周期，可变。**

**SshConnectionEntity — SSH 连接实体**

Java

```java
@Data @Builder @AllArgsConstructor @NoArgsConstructor
public class SshConnectionEntity {

    private Long id;
    private String connectionId;          // 业务主键（UUID）
    private String connectionName;        // 连接名称
    private String host;                  // 主机地址
    private Integer port;                 // 端口号
    private String username;              // 用户名
    private AuthTypeEnum authType;        // 认证类型（值对象）
    private String password;              // 密码
    private String privateKey;            // 私钥
    private Integer encrypted;            // 是否加密
    private ConnectionStatusEnum status;  // 连接状态（值对象）
    private String userId;                // 用户ID
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    /**
     * 校验必填字段
     */
    public void validate() {
        if (connectionName == null || connectionName.isBlank()) {
            throw new IllegalArgumentException("连接名称不能为空");
        }
        if (host == null || host.isBlank()) {
            throw new IllegalArgumentException("主机地址不能为空");
        }
        if (port == null || port <= 0 || port > 65535) {
            throw new IllegalArgumentException("端口号不合法");
        }
        if (username == null || username.isBlank()) {
            throw new IllegalArgumentException("用户名不能为空");
        }
    }
}
```

注意看 `validate()` 方法——这是实体的**业务行为**，校验规则是连接名称、主机地址、端口号、用户名这四个字段必须填写。这就是「富领域模型」的体现：**校验逻辑跟着数据走，而不是散落在 Controller 或 Service 中。**

**SshConnectionConfigEntity — SSH 连接高级配置实体**

Java

```java
@Data @Builder @AllArgsConstructor @NoArgsConstructor
public class SshConnectionConfigEntity {

    private Long id;
    private String connectionId;          // 关联的连接ID
    private Integer connectTimeout;       // 连接超时（秒）
    private Integer keepaliveInterval;    // 保活间隔（秒）
    private String startupCommand;        // 启动命令
    private Boolean compression;          // 是否压缩
    private Boolean strictHostKeyCheck;   // 严格主机密钥检查
    private String knownHosts;            // 已知主机密钥
    private LocalDateTime updatedAt;

    /**
     * 设置默认值
     */
    public SshConnectionConfigEntity withDefaults() {
        if (connectTimeout == null) connectTimeout = 10;
        if (keepaliveInterval == null) keepaliveInterval = 60;
        if (compression == null) compression = false;
        if (strictHostKeyCheck == null) strictHostKeyCheck = true;
        return this;
    }
}
```

`withDefaults()` 方法也是实体的业务行为——当用户不指定高级配置时，自动填充合理的默认值。这比在 Service 里写一堆 if-else 设置默认值要清晰得多。

> 编程的代码是对数据逻辑的呈现。把默认值逻辑放在 Entity 上，就是在表达"这些默认值属于这个实体"的语义。

### **4. 领域服务（Domain Service）**

#### **4.1 功能实现**

领域服务是业务逻辑的编排中心，它把 Entity、Repository、Port 串联起来，完成完整的业务流程。

**ISshConnectionDomainService — 领域服务接口**

Java

```java
public interface ISshConnectionDomainService {

    void createConnection(SshConnectionEntity entity, SshConnectionConfigEntity configEntity);
    void updateConnection(SshConnectionEntity entity, SshConnectionConfigEntity configEntity);
    void deleteConnection(String connectionId);
    SshConnectionEntity getConnection(String connectionId);
    List<SshConnectionEntity> getConnectionList(String userId);
    SshConnectionConfigEntity getConnectionConfig(String connectionId);
    boolean connect(String connectionId);
    void disconnect(String connectionId);
    boolean isConnected(String connectionId);
}
```

接口方法可以分为两类：

- **CRUD 操作：createConnection、updateConnection、deleteConnection、getConnection、getConnectionList、getConnectionConfig**
    
- **连接管理：connect、disconnect、isConnected**
    

**SshConnectionService — 领域服务实现**

我们挑几个核心方法来看：

**创建连接 — createConnection()**

Java

```java
@Override
public void createConnection(SshConnectionEntity entity, SshConnectionConfigEntity configEntity) {
    // 1. 校验必填字段（调用 Entity 自身的业务行为）
    entity.validate();

    // 2. 生成连接ID
    if (entity.getConnectionId() == null || entity.getConnectionId().isBlank()) {
        entity.setConnectionId(UUID.randomUUID().toString().replace("-", ""));
    }

    // 3. 设置默认值
    entity.setStatus(ConnectionStatusEnum.DISCONNECTED);
    if (entity.getPort() == null) {
        entity.setPort(22);
    }
    if (entity.getEncrypted() == null) {
        entity.setEncrypted(1);
    }
    if (entity.getUserId() == null || entity.getUserId().isBlank()) {
        entity.setUserId("default");
    }

    // 4. 保存连接
    repository.saveConnection(entity);

    // 5. 保存高级配置
    if (configEntity != null) {
        configEntity.setConnectionId(entity.getConnectionId());
        configEntity.withDefaults();
        repository.saveConnectionConfig(configEntity);
    }

    log.info("SSH连接创建成功 connectionId={}", entity.getConnectionId());
}
```

创建连接的流程很清晰：**校验 → 生成ID → 设默认值 → 保存基础信息 → 保存高级配置**。每一步都有明确的职责，不会把所有逻辑揉成一团。

**建立 SSH 连接 — connect()**

Java

```java
@Override
public boolean connect(String connectionId) {
    // 1. 查询连接信息
    SshConnectionEntity entity = repository.queryConnectionById(connectionId);
    if (entity == null) {
        throw new IllegalArgumentException("连接不存在");
    }

    // 2. 建立 SSH 连接（调用 Port 接口）
    boolean success = sshSessionService.connect(
            connectionId,
            entity.getHost(),
            entity.getPort(),
            entity.getUsername(),
            entity.getPassword(),
            entity.getPrivateKey()
    );

    // 3. 更新连接状态
    entity.setStatus(success ? ConnectionStatusEnum.CONNECTED : ConnectionStatusEnum.FAILED);
    repository.updateConnection(entity);

    return success;
}
```

connect() 方法的流程是：**查询配置 → 调用 Port 建立连接 → 更新状态**。注意这里的状态变更是由 Domain 层控制的——Port 只负责"连上还是没连上"，至于连上之后要做什么（更新状态），是 Domain Service 说了算。

#### **4.2 PasswordEncryptor — 密码加解密**

Java

```java
public class PasswordEncryptor {

    private static final String ALGORITHM = "AES/GCM/NoPadding";
    private static final int GCM_IV_LENGTH = 12;
    private static final int GCM_TAG_LENGTH = 128;
    private static final String DEFAULT_SECRET_KEY = "WaLiSSH2026SecretKey!!";

    private final SecretKeySpec keySpec;

    public PasswordEncryptor() {
        // 优先从环境变量读取密钥
        String key = System.getenv("WALISSH_SECRET_KEY");
        if (key == null || key.isBlank()) {
            key = DEFAULT_SECRET_KEY;
        }
        byte[] keyBytes = padOrTrim(key.getBytes(StandardCharsets.UTF_8), 32);
        this.keySpec = new SecretKeySpec(keyBytes, "AES");
    }

    public String encrypt(String plaintext) { ... }   // AES-256-GCM 加密
    public String decrypt(String ciphertext) { ... }   // AES-256-GCM 解密
    public boolean isEncrypted(String value) { ... }    // 判断是否已加密
}
```

几个设计亮点：

1. **AES-256-GCM 算法：比 ECB/CBC 模式更安全，自带认证标签，防篡改**
    
2. **随机 IV（初始化向量）：每次加密都生成新的 IV，同样的明文加密后密文不同，防重放（**`可以检索关键字，多理解一些`**）**
    
3. **环境变量密钥：生产环境通过** `WALISSH_SECRET_KEY` **环境变量注入密钥，不硬编码**
    
4. **isEncrypted() 判断：避免重复加密，更新时密码留空则保留原值**
    

> 👩🏻‍教书敲黑板：Infrastructure 层只做技术执行，不做业务判断。比如 SshSessionPort.connect() 只返回 true/false，不会帮你更新数据库状态。业务编排的职责在 Domain Service。

## **五、启动测试**

### **5.1 测试类说明**

我们在 `walissh-server-app/src/test` 下编写了完整的领域服务测试类 `SshConnectionDomainServiceTest`，覆盖了以下场景：

|**测试方法**|**说明**|
|---|---|
|test_createConnection_withConfig|创建连接（密码认证 + 高级配置）|
|test_createConnection_privateKey_noConfig|创建连接（私钥认证 + 无配置）|
|test_createConnection_validateFail|创建连接 - 必填字段校验|
|test_updateConnection|更新连接（密码留空保留原值）|
|test_updateConnection_notExist|更新不存在的连接|
|test_deleteConnection|删除连接|
|test_getConnection|查询单个连接|
|test_getConnection_notExist|查询不存在的连接|
|test_getConnectionList|查询用户连接列表|
|test_getConnectionConfig|查询高级配置|
|test_connect|建立 SSH 连接|
|test_disconnect|断开 SSH 连接|
|test_isConnected|检查连接状态|
|test_fullLifecycle|完整生命周期（创建→查询→更新→删除）|

### **2. 核心测试代码**

**创建连接测试：**

Java

```java
@Test
public void test_createConnection_withConfig() {
    SshConnectionEntity entity = SshConnectionEntity.builder()
            .connectionName("测试连接-密码认证")
            .host("192.168.1.100")
            .port(22)
            .username("xiaofuge")
            .authType(AuthTypeEnum.PASSWORD)
            .password("testPassword123")
            .userId("test-user")
            .build();

    SshConnectionConfigEntity configEntity = SshConnectionConfigEntity.builder()
            .connectTimeout(15)
            .keepaliveInterval(30)
            .startupCommand("echo hello")
            .compression(true)
            .strictHostKeyCheck(false)
            .build();

    sshConnectionDomainService.createConnection(entity, configEntity);

    Assert.assertNotNull("连接ID不应为空", entity.getConnectionId());
    Assert.assertEquals("默认状态应为未连接",
            ConnectionStatusEnum.DISCONNECTED, entity.getStatus());

    // 验证查询结果
    SshConnectionEntity result = sshConnectionDomainService.getConnection(
            entity.getConnectionId());
    Assert.assertNotNull("查询结果不应为空", result);
    Assert.assertEquals("连接名称应匹配", "测试连接-密码认证",
            result.getConnectionName());
}
```

**必填字段校验测试：**

Java

```java
@Test(expected = IllegalArgumentException.class)
public void test_createConnection_validateFail() {
    SshConnectionEntity entity = SshConnectionEntity.builder()
            .connectionName("")
            .host(null)
            .build();

    // 应抛出 IllegalArgumentException
    sshConnectionDomainService.createConnection(entity, null);
}
```

**完整生命周期测试：**

Java

```java
@Test
public void test_fullLifecycle() {
    // 1. 创建 → 2. 查询 → 3. 更新 → 4. 查询验证 → 5. 删除 → 6. 查询验证
    SshConnectionEntity createEntity = SshConnectionEntity.builder()
            .connectionName("生命周期测试连接")
            .host("192.168.1.100")
            .port(22)
            .username("lifecycle-user")
            .authType(AuthTypeEnum.PASSWORD)
            .password("lifecycle-password")
            .userId("lifecycle-user")
            .build();

    sshConnectionDomainService.createConnection(createEntity, null);
    String connectionId = createEntity.getConnectionId();

    // 查询
    SshConnectionEntity queryResult = sshConnectionDomainService.getConnection(connectionId);
    Assert.assertEquals("生命周期测试连接", queryResult.getConnectionName());

    // 更新
    SshConnectionEntity updateEntity = SshConnectionEntity.builder()
            .connectionId(connectionId)
            .connectionName("生命周期测试连接-已更新")
            .host("192.168.1.200")
            .port(2222)
            .username("updated-user")
            .authType(AuthTypeEnum.PASSWORD)
            .password("")  // 密码留空保留原值
            .build();
    sshConnectionDomainService.updateConnection(updateEntity, null);

    // 删除
    sshConnectionDomainService.deleteConnection(connectionId);
    Assert.assertNull(sshConnectionDomainService.getConnection(connectionId));
}
```

### **3. 测试结果**

运行测试，控制台输出如下：

Java

```java
26-06-20.15:30:22.233 [main] INFO  SshConnectionService - SSH连接创建成功 connectionId=0eb185a6c2964c50be6a8a4bf917c2c9
26-06-20.15:30:22.348 [main] INFO  SshConnectionService - SSH连接更新成功 connectionId=0eb185a6c2964c50be6a8a4bf917c2c9
26-06-20.15:30:22.456 [main] INFO  SshConnectionService - SSH连接删除成功 connectionId=0eb185a6c2964c50be6a8a4bf917c2c9

=== 完整生命周期测试通过 ===
```

在你测试完成到这，基本就把领域的各个内容跑通了。