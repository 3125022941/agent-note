## **一、本章诉求**

在上一节我们做了 SSH 连接服务器的基础设施实现，并做了单测验证。那么接下来，我们要考虑把关于 SSH 的配置信息存储到数据库中，这样才能持久化的操作。

本节课程，主要完成以下内容：

1. **理解 SSH 连接配置的业务需求，明确表结构设计的目标**
    
2. **掌握表拆分设计的思想，理解为什么要把配置拆成两张表**
    
3. **学习字段类型选择的原则，包括 varchar、tinyint、longtext 的使用场景**
    
4. **了解索引设计的最佳实践，包括主键、唯一索引、普通索引的作用**
    
5. **理解数据加密存储的方案，密码和私钥为什么要加密、怎么加密**
    

> 你可以先尝试按照这样的分析进行库表设计，之后在看下文的内容。

## **二、库表关系**

在开始设计表结构之前，我们先来分析一下 SSH 连接配置的业务需求。

### **2.1 需求分析**

在我们上一节做案例的时候可以看到，SSH 连接配置，简单来说就是用户在 WaLiSSH 客户端中保存的服务器连接信息。主要包括以下几类信息：

**基础连接信息：**

- **连接名称（如"腾讯云服务器"）**
    
- **主机地址（如"140.143.183.225"）**
    
- **端口号（默认 22）**
    
- **用户名（如"root"、"ubuntu"）**
    
- **认证方式（密码 or 私钥）**
    
- **认证凭证（密码 or 私钥内容）**
    

**高级配置信息：**

- **连接超时时间（默认 10 秒）**
    
- **保活间隔（默认 60 秒）**
    
- **是否启用压缩**
    
- **是否严格检查主机密钥**
    
- **已知主机密钥列表**
    
- **连接后执行的启动命令**
    

**系统管理信息：**

- **用户ID（如果是公司里使用，有登录权限操作的时候，可以区分不同用户的配置）**
    
- **连接状态（未连接、已连接、连接中、连接失败）**
    
- **加密标志（标识凭证是否加密）**
    
- **创建时间、更新时间**
    
- **逻辑删除标志**
    

### **2.2 表拆分设计**

面对这么多信息，我们是不是要设计一张大表把所有字段都放进去呢？

**答案是：不建议。**

为什么？因为这些信息在使用频率上是有明显差异的：

- **基础信息（主机、端口、用户名）几乎每次连接都要用到**
    
- **高级配置（超时时间、保活间隔、压缩选项）只在首次配置时设置，后续很少修改**
    
- **认证凭证（密码、私钥）只在连接时用到，平时基本不访问**
    

如果把所有信息放在一张表里，查询基础信息时就要把大量不常用的数据也读出来，不仅浪费内存，还会降低查询效率。

**所以，我们采用表拆分设计：**

- **ssh_connection 表：存储基础连接信息 + 认证凭证，高频访问**
    
- **ssh_connection_config 表：存储高级配置信息，低频访问**
    

> 像是这样的库表设计，拆分库表，在日常的工作中也是非常多的。

### **2.3 整体ER图**

下面是完整的库表关系设计图，大家可以对照着看：

![walissh-1-4-01.png](https://article-images.zsxq.com/Foo9tjVG1IJv47rtbfDmG_leuz3u)

> 上图是 [draw.io](http://draw.io/) 绘制的 ER 图，源文件位于 `docs/draw.io/walissh-table-design.drawio`

## **三、库表设计**

接下来，小傅哥带大家逐张表分析字段设计。

### **3.1 ssh_connection 表（SSH连接配置表）**

这是核心表，存储 SSH 连接的基础信息和认证凭证。

SQL

```sql
CREATE TABLE `ssh_connection` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `connection_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '连接唯一标识(UUID)',
  `connection_name` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '连接名称',
  `host` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '主机地址',
  `port` int NOT NULL DEFAULT '22' COMMENT '端口号',
  `username` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '用户名',
  `auth_type` tinyint NOT NULL DEFAULT '1' COMMENT '认证类型:1-密码,2-私钥',
  `password` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '密码(加密存储)',
  `private_key` longtext COLLATE utf8mb4_unicode_ci COMMENT '私钥内容(加密存储)',
  `encrypted` tinyint NOT NULL DEFAULT '1' COMMENT '是否加密:0-否,1-是',
  `status` tinyint NOT NULL DEFAULT '0' COMMENT '连接状态:0-未连接,1-已连接,2-连接中,3-连接失败',
  `user_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'default' COMMENT '用户ID',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` tinyint NOT NULL DEFAULT '0' COMMENT '逻辑删除:0-未删除,1-已删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_connection_id` (`connection_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_status` (`status`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='SSH连接配置表';
```

#### **字段设计说明**

|**字段**|**类型**|**说明**|**设计思路**|
|---|---|---|---|
|id|bigint|自增主键|物理主键，MyBatis 自动回填|
|connection_id|varchar(64)|UUID唯一标识|业务主键，用于表间关联和API调用|
|connection_name|varchar(128)|连接名称|用户自定义的友好名称|
|host|varchar(255)|主机地址|支持IP地址和域名|
|port|int|端口号|默认22，大多数SSH服务器使用此端口|
|username|varchar(128)|用户名|Linux 系统的登录用户名|
|auth_type|tinyint|认证类型|1-密码，2-私钥，用数字枚举更节省空间|
|password|varchar(512)|密码|**加密存储**，长度留足余量|
|private_key|longtext|私钥内容|可能很长，用 longtext 类型|
|encrypted|tinyint|加密标志|标识凭证是否已加密，默认1-是|
|status|tinyint|连接状态|0-未连接,1-已连接,2-连接中,3-连接失败|
|user_id|varchar(64)|用户ID|区分不同用户的配置，默认'default'|
|created_at|datetime|创建时间|自动填充，记录首次创建时间|
|updated_at|datetime|更新时间|自动刷新，每次更新时自动变更|
|deleted|tinyint|逻辑删除|0-未删除,1-已删除，软删除标记|

#### **索引设计**

SQL

```sql
PRIMARY KEY (id)                    -- 物理主键，聚簇索引
UNIQUE KEY uk_connection_id         -- 业务主键，保证唯一性
KEY idx_user_id                     -- 用户维度查询
KEY idx_status                      -- 按连接状态筛选
KEY idx_created_at                  -- 按创建时间排序
```

> 👩🏻‍🏫敲黑板：索引不是越多越好。每个索引都会增加写入开销，但能显著提升查询效率。这里我们根据实际查询场景设计了 4 个普通索引。

#### **设计亮点**

**1. 双主键设计**

我们同时保留了 `id`（物理主键）和 `connection_id`（业务主键）：`有时候面试也会问有几个主键`

- `id` **是自增 bigint，作为表的聚簇索引，提升插入性能和范围查询效率**
    
- `connection_id` **是 UUID 字符串，作为业务主键，方便 API 调用和表间关联，避免暴露自增ID。同时如果做分库分表以及还要做 ES 数据聚合的时候，有唯一 UUID 也能确保全局统一的唯一性。**
    

**2. 密码和私钥加密存储**

Rust

```rust
auth_type = 1（密码认证） → 密码存入 password 字段（AES加密）
auth_type = 2（私钥认证） → 私钥存入 private_key 字段（RSA加密）
encrypted = 1              → 标识已加密
encrypted = 0              → 未加密（一般不会出现）
```

**3. 逻辑删除**

使用 `deleted` 字段代替物理删除，好处是：

- **保留历史数据，方便审计追溯**
    
- **避免外键关联问题**
    
- **误删后可以恢复**
    

> 所以，你要知道你在互联网里的数据，很多时候你点了删除，也只是逻辑删除，打个标记，不会真的给你删除。

**4. 自动时间戳**

SQL

```sql
DEFAULT CURRENT_TIMESTAMP           -- 创建时自动填充
ON UPDATE CURRENT_TIMESTAMP         -- 更新时自动刷新
```

这样我们在代码中就不需要手动维护这两个字段了。

### **3.2 ssh_connection_config 表（SSH连接高级配置表）**

这张表存储 SSH 连接的高级配置，与 `ssh_connection` 表通过 `connection_id` 一对一关联。

SQL

```sql
CREATE TABLE `ssh_connection_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `connection_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联的连接ID',
  `connect_timeout` int NOT NULL DEFAULT '10' COMMENT '连接超时时间(秒)',
  `keepalive_interval` int NOT NULL DEFAULT '60' COMMENT '保活间隔(秒)',
  `startup_command` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '连接后执行的启动命令',
  `compression` tinyint NOT NULL DEFAULT '0' COMMENT '是否压缩:0-否,1-是',
  `strict_host_key_check` tinyint NOT NULL DEFAULT '1' COMMENT '严格主机密钥检查:0-否,1-是',
  `known_hosts` longtext COLLATE utf8mb4_unicode_ci COMMENT '已知主机密钥列表',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_connection_id` (`connection_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='SSH连接高级配置表';
```

#### **字段设计说明**

|**字段**|**类型**|**默认值**|**说明**|
|---|---|---|---|
|id|bigint|-|自增主键|
|connection_id|varchar(64)|-|关联的连接ID（唯一）|
|connect_timeout|int|10|连接超时时间（秒）|
|keepalive_interval|int|60|保活间隔（秒）|
|startup_command|varchar(512)|NULL|连接后执行的启动命令|
|compression|tinyint|0|是否压缩：0-否, 1-是|
|strict_host_key_check|tinyint|1|严格主机密钥检查：0-否, 1-是|
|known_hosts|longtext|NULL|已知主机密钥列表|
|updated_at|datetime|NOW()|更新时间（自动刷新）|

#### **设计亮点**

**1. 一对一关联**

`connection_id` 字段既是业务外键，也是唯一索引 `uk_connection_id`。每张连接配置表记录，最多对应一条高级配置记录。

**2. INSERT OR UPDATE 操作**

高级配置不像基础配置那样频繁更新，所以我们使用了 MySQL 的 `ON DUPLICATE KEY UPDATE` 语法：

SQL

```sql
INSERT INTO ssh_connection_config (...) VALUES (...)
ON DUPLICATE KEY UPDATE
    connect_timeout = VALUES(connect_timeout),
    keepalive_interval = VALUES(keepalive_interval),
    ...
```

这样在插入时如果 `connection_id` 已存在，会自动更新已有记录，避免了先查询再判断的逻辑。

**3. 合理的默认值**

|**配置项**|**默认值**|**设计理由**|
|---|---|---|
|connect_timeout|10秒|大多数内网SSH连接10秒内可完成握手|
|keepalive_interval|60秒|每分钟发送一次保活包，防止连接断开|
|compression|0（关闭）|现代网络带宽充足，压缩反而消耗CPU|
|strict_host_key_check|1（开启）|安全优先，首次连接需人工确认|

### **3.3 初始测试数据**

为了方便测试，我们在建表时插入了两条初始数据：

SQL

```sql
-- SSH连接配置表
INSERT INTO ssh_connection VALUES
  (2, '0eb185a6c2964c50be6a8a4bf917c2c9', '腾讯云服务器-测试机', '140.143.183.225', 22, 'ubuntu', 1, '加密后的密码', NULL, 1, 1, 'default', ...),
  (4, '6779824e51c0424fb724a94df114104c', '115.190.107.206', '115.190.107.206', 22, 'root', 1, '加密后的密码', NULL, 1, 1, 'default', ...);

-- SSH连接高级配置表
INSERT INTO ssh_connection_config VALUES
  (4, '0eb185a6c2964c50be6a8a4bf917c2c9', 30, 60, NULL, 0, 1, NULL, ...),
  (5, 'b6883fbff36d4e34adf758336da7f258', 30, 60, NULL, 0, 1, NULL, ...),
  (6, '6779824e51c0424fb724a94df114104c', 30, 60, NULL, 0, 1, NULL, ...);
```

> 注意：密码字段存储的是加密后的密文，实际开发中需要使用 AES 或 RSA 加密算法对明文密码进行加密后再入库。这部分操作会在后续的代码层处理。

## **四、工程开发**

表结构设计完成后，接下来我们看一下持久层的实现。

### **4.1 工程结构**

![walissh-1-4-02.png](https://article-images.zsxq.com/Fot5DMObYvArRvMqsXHHYyZoNFEF)![walissh-1-4-03.png](https://article-images.zsxq.com/Frx1504CzN6MNqGnjCtROVTWj3YN)

如图，设计库表后，在工程内添加对应的 PO、DAO、Mapper，以及编写测试类。注意 pom 文件要开启对 mysql、mybatis 的引入。

### **4.2 PO（持久化对象）**

PO 是数据库表的直接映射，字段名与数据库列名一一对应：

Java

```java
@Data @Builder @AllArgsConstructor @NoArgsConstructor
public class SshConnectionPO {
    private Long id;                         // 自增主键
    private String connectionId;              // 连接唯一标识(UUID)
    private String connectionName;            // 连接名称
    private String host;                      // 主机地址
    private Integer port;                     // 端口号
    private String username;                  // 用户名
    private Integer authType;                 // 认证类型:1-密码,2-私钥
    private String password;                  // 密码(加密存储)
    private String privateKey;                // 私钥内容(加密存储)
    private Integer encrypted;                // 是否加密:0-否,1-是
    private Integer status;                   // 连接状态
    private String userId;                    // 用户ID
    private LocalDateTime createdAt;          // 创建时间
    private LocalDateTime updatedAt;          // 更新时间
    private Integer deleted;                  // 逻辑删除:0-未删除,1-已删除
}
```

### **4.3 DAO 接口**

Java

```java
@Mapper
public interface ISshConnectionDAO {
    void insert(SshConnectionPO po);                              // 插入配置
    void update(SshConnectionPO po);                              // 更新配置
    void delete(@Param("connectionId") String connectionId);      // 逻辑删除
    SshConnectionPO queryByConnectionId(@Param("connectionId") String connectionId);  // 查询
    List<SshConnectionPO> queryListByUserId(@Param("userId") String userId);          // 列表查询
}

@Mapper
public interface ISshConnectionConfigDAO {
    void insertOrUpdate(SshConnectionConfigPO po);                // 插入或更新
    SshConnectionConfigPO queryByConnectionId(String connectionId); // 查询
}
```

### **4.4 MyBatis Mapper XML**

以 `ssh_connection_mapper.xml` 为例：

Java

```java
<mapper namespace="cn.bugstack.ai.infrastructure.dao.ISshConnectionDAO">

    <resultMap id="SshConnectionMap" type="cn.bugstack.ai.infrastructure.dao.po.SshConnectionPO">
        <id column="id" property="id"/>
        <result column="connection_id" property="connectionId"/>
        <result column="connection_name" property="connectionName"/>
        <!-- ... 其他字段映射 ... -->
    </resultMap>

    <insert id="insert" parameterType="..." useGeneratedKeys="true" keyProperty="id">
        INSERT INTO ssh_connection (
            connection_id, connection_name, host, port, username, auth_type,
            password, private_key, encrypted, status, user_id, deleted
        ) VALUES (#{connectionId}, #{connectionName}, #{host}, ...)
    </insert>

    <update id="delete">
        UPDATE ssh_connection SET deleted = 1 WHERE connection_id = #{connectionId}
    </update>

    <select id="queryByConnectionId" resultMap="SshConnectionMap">
        SELECT * FROM ssh_connection
        WHERE connection_id = #{connectionId} AND deleted = 0
    </select>
</mapper>
```

> 星球里还有一套手写MyBatis，感兴趣源码深入学习的也可以折腾下。

## **五、测试验证**

### **1. 前置说明**

- **创建数据库 walissh 导入数据库表数据，**`/docs/dev-ops/mysql/bak/1-4-walissh.sql`
    
- **application-dev.yml 文件里配置数据库链接信息，打开 mybatis 配置。**
    

### **2. 单元测试**

Java

```java
@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class SshConnectionDAOTest {

    @Resource
    private ISshConnectionDAO sshConnectionDAO;

    /**
     * 测试：插入SSH连接配置
     */
    @Test
    public void test_insert() {
        // 构造测试数据
        SshConnectionPO po = SshConnectionPO.builder()
                .connectionId("test-insert-" + System.currentTimeMillis())
                .connectionName("测试连接-插入")
                .host("192.168.1.100")
                .port(22)
                .username("testuser")
                .authType(1)
                .password("testPassword123")
                .privateKey(null)
                .encrypted(1)
                .status(0)
                .userId("default")
                .build();

        // 执行插入
        sshConnectionDAO.insert(po);

        // 验证自增主键已回填
        Assert.assertNotNull("主键不应为空", po.getId());
        log.info("测试结果：插入成功，主键ID:{}", po.getId());
    }
  
    // ... 省略部分
}  
```

Java

```java
26-06-14.10:58:22.233 [main            ] INFO  HikariDataSource       - HikariPool-1 - Start completed.
26-06-14.10:58:22.248 [main            ] INFO  SshConnectionDAOTest   - 测试结果：插入成功，主键ID:6
26-06-14.10:58:22.253 [SpringApplicationShutdownHook] INFO  HikariDataSource       - HikariPool-1 - Shutdown initiated...
26-06-14.10:58:22.254 [SpringApplicationShutdownHook] INFO  HikariDataSource       - HikariPool-1 - Shutdown completed.
```

- **测试完成，其他的测试类可以自己再验证。**