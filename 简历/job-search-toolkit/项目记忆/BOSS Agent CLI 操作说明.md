# BOSS Agent CLI 操作说明

## 启动位置

在 PowerShell 中进入项目目录：

```powershell
cd F:\obsidian_agent\agent\简历\job-search-toolkit\boss-agent-cli
```

主程序是 `boss.exe`。可在当前 PowerShell 会话中设置简写：

```powershell
Set-Alias boss .\.venv\Scripts\boss.exe
```

之后所有命令均以 `boss` 开头。例如：

```powershell
boss --help
boss doctor
```

如果没有设置别名，请写完整命令：

```powershell
.\.venv\Scripts\boss.exe doctor
```

## 第一次试用：安全的只读命令

以下命令只查看本地配置、支持能力或帮助信息，不会登录、投递或发送消息：

```powershell
boss --help
boss doctor
boss status
boss cities
boss platforms
boss config
boss schema
boss search --help
boss resume --help
boss shortlist --help
```

说明：`doctor` 显示“未登录”“Cookie 缺失”或“CDP 不可用”在尚未配置账号时属于正常状态。不要仅为了清除这些提示而执行登录。

## 推荐的岗位整理流程

1. 查看搜索参数：

   ```powershell
   boss search --help
   ```

2. 根据帮助填写关键词、城市和筛选条件，执行一次小范围搜索。
3. 用 `boss show 编号` 或 `boss detail ...` 查看感兴趣的岗位详情。
4. 将合适岗位加入 `shortlist` 候选池，之后可用 `export` 导出为 CSV 或 JSON。
5. 再结合实际经历修改简历；任何 AI 建议都必须人工核对，不能编造信息。

搜索、职位详情和收藏等网络只读功能通常也需要有效的登录态。未授权时停留在帮助、配置和本地简历管理即可。

## 本地简历与分析

```powershell
boss resume --help
boss ai --help
boss recommend --help
```

- `resume`：本地简历管理。
- `ai`：AI 简历优化。输入前先确认数据是否允许提供给所选模型或服务。
- `recommend`：基于简历生成职位推荐；推荐结果需要自行核实。

## 敏感命令：必须先明确确认

以下命令可能登录账号、读取/保存认证信息、与招聘方沟通、投递、交换联系方式，或运行持续自动化。执行前必须由用户针对本次操作明确确认具体目标和范围：

```text
login       logout      greet       batch-greet
apply       exchange    follow-up   agent
crawl       watch       chatmsg     me
```

尤其不要在不确认岗位、招聘方、消息内容和数量的情况下使用 `greet`、`batch-greet` 或 `apply`。

## 常用排查

```powershell
boss doctor
boss status
boss config
```

项目位于含中文字符的目录。为兼容 Python 3.11，保留 `F:\job-search-toolkit` 这个目录联接；它不是第二份项目副本，也不要删除。实际源码目录仍是：

```text
F:\obsidian_agent\agent\简历\job-search-toolkit\boss-agent-cli
```
