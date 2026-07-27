---
项目: ai-ops-mini
阶段: 第0阶段
主题: 创建最小SpringBoot项目
状态: 已完成
创建日期: 2026-07-27
---

# 10-第0阶段：创建最小SpringBoot项目

## 这一阶段只做什么？

只做一件事：

> 创建一个最小 Spring Boot 项目，并让它能启动。

## 目标目录

准备创建在：

```text
the way to the agent/项目3：ai运维工具/ai-ops-mini
```

## 最小结构

```text
ai-ops-mini
├── pom.xml
└── src/main/java/com/example/aiops
    └── AiOpsMiniApplication.java
```

## 这一阶段不做什么？

- 不写 Controller
- 不接 AI
- 不执行 shell
- 不加数据库
- 不对照复杂源码

## 完成标准

能运行：

```bash
mvn spring-boot:run
```

并看到 Spring Boot 启动成功。



## 对照原项目

这个阶段只对应原项目的一个文件：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-app/src/main/java/cn/bugstack/ai/Application.java]]

也就是：

```text
AiOpsMiniApplication.java
≈ Application.java
```

## 下一步操作

如果你确认，我们下一步就创建 `ai-ops-mini` 目录和这两个文件：

```text
pom.xml
AiOpsMiniApplication.java
```

## 执行记录

2026-07-27 已创建最小项目文件：

```text
ai-ops-mini
├── pom.xml
└── src/main/java/com/example/aiops/AiOpsMiniApplication.java
```

当前环境已完成用户级安装：

```text
JDK 17: ~/.local/opt/jdk-17
Maven : ~/.local/opt/maven
mvn   : ~/.local/bin/mvn
javac : ~/.local/bin/javac
java17: ~/.local/bin/java17
```

验证命令：

```bash
cd "the way to the agent/项目3：ai运维工具/ai-ops-mini"
mvn -q -DskipTests package
timeout 90s mvn -q spring-boot:run
```

验证结果：

```text
package: PASS
Started AiOpsMiniApplication
Tomcat started on port 8080
```


## 下一阶段

进入：第 1 阶段，创建普通聊天接口 `POST /api/chat`。
