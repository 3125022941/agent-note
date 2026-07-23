# Claudian Planner

Claudian Planner 是一个本地优先的对话式个人计划应用。它支持通过对话管理日程、待办和备忘，并提供看板、轻量农场激励、本地加密存储、本地提醒和只读日历导入能力。

## 功能概览

- **聊天式反馈**：发送后会显示用户消息、Agent 回复、确认卡、保存成功或失败提示；新消息会清理旧确认卡，避免误点历史草稿。
- **模型理解 v0**：如果启动环境里配置了 `DEEPSEEK_API_KEY`，应用会优先使用 DeepSeek Chat Completions API 和 `deepseek-v4-flash` 理解自然语言；没有配置或调用失败时自动回退本地规则。
- **对话创建计划**：输入“明晚 8 点健身”“明天下午我要浇花”“待办：买菜”等自然语言，生成结构化确认卡。
- **确认后写入**：新增计划前必须确认，避免误操作。
- **计划看板**：按 Today、Upcoming、Inbox、Completed 查看事项。
- **本地加密存储**：计划数据保存在本机加密文件中。
- **本地提醒**：支持为未来日程安排本地通知。
- **轻量农场激励**：完成本地事项会获得农场成长反馈，不惩罚遗漏任务。
- **撤销最近操作**：支持撤销最近一次写操作。
- **只读日历导入**：可通过 CLI 从 `.ics` 文件导入外部日历事件；导入事件只读，不可完成或编辑。

## 项目位置

```bash
hj_time/apps/claudian_planner
```

相关文档位于：

```bash
hj_time/docs
```

## 运行桌面应用（Linux）

如果当前 shell 找不到 Flutter，先设置 PATH：

```bash
export PATH="$HOME/development/flutter/bin:$PATH"
```

进入项目目录并启动：

```bash
cd hj_time/apps/claudian_planner
flutter pub get
flutter run -d linux
```

如果要启用 DeepSeek 模型理解，在同一个终端先设置 API Key，再启动：

```bash
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
flutter run -d linux
```

默认模型是 `deepseek-v4-flash`。如需切换到其他 DeepSeek 模型，例如 `deepseek-v4-pro`：

```bash
export DEEPSEEK_MODEL="deepseek-v4-pro"
flutter run -d linux
```

如果不设置 `DEEPSEEK_API_KEY`，应用仍会正常运行，只是使用本地规则解析。

也可以先构建再运行：

```bash
cd hj_time/apps/claudian_planner
flutter build linux --debug --no-pub
./build/linux/x64/debug/bundle/claudian_planner
```

## 使用 CLI

查看当前事项：

```bash
cd hj_time/apps/claudian_planner
dart run bin/claudian.dart list
```

新增事项但不写入，只显示确认信息：

```bash
dart run bin/claudian.dart add "明晚 8 点健身"
```

确认并写入事项：

```bash
dart run bin/claudian.dart add --confirm "明晚 8 点健身"
```

完成事项：

```bash
dart run bin/claudian.dart complete <item-id>
```

撤销最近操作：

```bash
dart run bin/claudian.dart undo
```

从 `.ics` 文件只读导入日历：

```bash
dart run bin/claudian.dart calendar import --ics /path/to/calendar.ics
```

## 开发与验证

运行测试：

```bash
cd hj_time/apps/claudian_planner
flutter test
```

静态分析：

```bash
dart analyze
```

Linux 构建验证：

```bash
flutter build linux --debug --no-pub
```

## 设计原则

- 本地优先，离线可用。
- 写操作必须确认。
- 外部日历首版只读导入，避免误改用户原始日历。
- 农场只做正向激励，不惩罚用户。
- 所有核心逻辑优先放在可测试的 Dart domain/application 层。
