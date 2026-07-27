---
项目: ai-ops-mini
阶段: 第0阶段
主题: 创建最小SpringBoot项目
状态: 已创建文件，待安装 Maven/JDK 后启动验证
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

当前环境检查结果：

```text
java  存在
mvn   不存在
javac 不存在
```

因此本阶段现在只能确认“文件已创建”，还不能确认 `mvn spring-boot:run` 可以启动。

下一步需要先安装 Maven 和 JDK，或者提供一个带 Maven/JDK 的开发环境。
