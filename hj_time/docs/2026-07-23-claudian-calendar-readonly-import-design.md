# Claudian Planner 系统日历只读导入：设计规格

**日期：** 2026-07-23  
**状态：** 已获用户确认，待用户审阅  
**所属项目：** Claudian 对话式个人计划 Agent  
**目标：** 在不破坏本地优先与安全确认原则的前提下，把外部系统日历事件导入 Claudian Planner 的今日/即将到来看板。

## 1. 背景与目标

现有 MVP 已支持本地加密保存日程、待办、备忘、确认卡、撤销、本地提醒和轻量农场。下一步最高价值能力是让用户在 Claudian 中看到已有外部日程，从而把“我今天有哪些安排”和“我还能安排什么”放进同一个对话与看板上下文。

首版日历同步采用**只读导入**，而不是双向同步。Claudian 可以读取外部事件并展示，但不能修改、删除或完成这些外部事件。这符合个人用户的安全预期，也避免误改系统日历造成信任损失。

## 2. 首版范围

### 包含

- 新增外部日历连接抽象 `CalendarConnector`。
- 新增系统/本机日历导入服务，首版按平台能力实现一个可验证连接器。
- 将外部日历事件转换为 `PlannerItem` 并保存到现有加密仓库。
- 在今日和即将到来看板中展示外部事件。
- 对外部事件显示“外部日历 / 只读”来源标识。
- 导入去重、外部更新覆盖、本地已移除标记。
- 对话和 CLI 支持触发导入、查看导入摘要。
- 导入失败不影响本地 Planner 数据。

### 不包含

- 双向同步。
- 修改、删除、完成外部日历事件。
- Google Calendar、Outlook Calendar OAuth 深度集成。
- 跨设备云同步。
- 复杂重复规则展开；首版只导入连接器给出的具体事件实例。

## 3. 用户体验

用户可以通过对话说：“同步一下日历”或“导入今天的系统日历”。Claudian 执行只读导入后返回摘要，例如：

```text
已导入系统日历：新增 3 个，更新 1 个，外部移除 0 个。
这些事件会显示在今日和即将到来中，并标记为只读。
```

在看板中，外部事件与本地日程一起按时间排序，但操作不同：

- 可以查看标题、开始时间、结束时间、来源。
- 不显示完成按钮。
- 不允许编辑或删除。
- 可以基于外部事件创建本地待办或备忘，例如“为这个会议加一个准备材料待办”。

如果连接器不可用，界面提示原因并保留本地功能，例如“当前平台暂未启用系统日历读取，你仍可手动创建日程”。

## 4. 数据模型变更

在 `PlannerItem` 增加外部来源字段：

```text
PlannerItem {
  existing fields...
  externalSourceId?: string
  externalEventId?: string
  isReadOnly: bool
  lastImportedAt?: DateTime
  externalRemovedAt?: DateTime
}
```

字段含义：

- `externalSourceId`：外部来源标识，例如 `system-calendar` 或后续的 `google-calendar`。
- `externalEventId`：外部事件唯一 ID，由连接器提供。
- `isReadOnly`：是否禁止本地编辑、删除、完成。
- `lastImportedAt`：最近一次成功导入该事件的时间。
- `externalRemovedAt`：连接器不再返回该事件时的标记时间；首版不静默删除记录。

去重键为：

```text
externalSourceId + externalEventId
```

如果外部事件内容变化，导入服务更新标题、时间、时长、时区和 `lastImportedAt`。如果外部事件消失，导入服务只设置 `externalRemovedAt`，避免用户误以为 Claudian 删除了历史记录。

## 5. 架构

```text
Conversation / CLI / UI
  ↓
CalendarImportController
  ↓
CalendarImportService
  ├─ CalendarConnector 接口
  ├─ PlannerRepository 加密仓库
  └─ ImportSummary 结果
  ↓
Board / Chat 摘要刷新
```

### 组件职责

- `CalendarConnector`：只负责按时间范围读取外部事件，不写外部系统。
- `CalendarEvent`：连接器返回的纯数据对象，不依赖 Flutter UI。
- `CalendarImportService`：执行导入、去重、更新、移除标记，并保存快照。
- `ImportSummary`：返回新增、更新、移除、跳过、错误数量。
- `PlannerService`：继续负责本地创建、更新、完成、撤销；需要拒绝对 `isReadOnly == true` 的写操作。
- `BoardPage`：展示来源徽标，并禁用外部事件的编辑/完成动作。
- `ChatPage` 和 CLI：提供“导入日历”入口与结果摘要。

## 6. 数据流

1. 用户触发导入。
2. Controller 请求最近一段时间窗口，例如从今天前 7 天到未来 30 天。
3. Connector 返回外部事件列表。
4. ImportService 读取当前 `PlannerSnapshot`。
5. 按 `externalSourceId + externalEventId` 判断新增或更新。
6. 对之前导入过但本次没出现的事件设置 `externalRemovedAt`。
7. 保存加密快照。
8. UI 和 CLI 展示 `ImportSummary`。

首版导入窗口固定，后续可以在设置中开放。

## 7. 错误处理与安全原则

- 连接器不可用：返回 `ImportSummary` 错误信息，不修改快照。
- 权限不足：提示用户去系统设置授权，不影响本地事项。
- 单个事件解析失败：跳过该事件并计入 `skipped`，继续导入其他事件。
- 仓库保存失败：不展示成功摘要，保留错误原因。
- 只读事件写保护：`PlannerService.update`、`complete` 和后续删除能力必须拒绝只读事件。
- 外部移除不等于本地删除：首版只标记移除，便于审计和避免困惑。

## 8. 测试策略

- `CalendarImportService` 单元测试：新增、更新、外部移除标记、跳过坏数据。
- `PlannerService` 单元测试：只读事件不能更新或完成。
- `PlannerItem` 序列化测试：外部字段可加密持久化并向后兼容旧快照。
- CLI 测试：`calendar import` 输出导入摘要。
- Widget 测试：看板显示“只读/外部日历”标识，并隐藏完成按钮。
- 回归测试：本地创建、完成、撤销、农场奖励不受外部导入影响。

## 9. 验收标准

1. 用户可以通过对话或 CLI 触发一次只读日历导入。
2. 导入事件出现在今日/即将到来看板，且有清晰来源标识。
3. 重复导入不会产生重复事项。
4. 外部事件标题或时间变化后，再次导入会更新本地展示。
5. 外部事件消失后，本地记录被标记为外部已移除，而不是静默删除。
6. 用户无法完成、编辑或删除外部只读事件。
7. 导入失败不会损坏现有本地加密数据。

## 10. 后续扩展

- 增加 Google Calendar 只读连接器。
- 增加 Outlook Calendar 只读连接器。
- 增加用户可配置导入窗口。
- 在稳定只读导入后，再设计带冲突解决的显式双向同步。
