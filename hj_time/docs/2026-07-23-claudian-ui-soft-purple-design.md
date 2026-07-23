# Claudian Planner UI 改版设计 · 柔和紫语

**日期**：2026-07-23
**状态**：设计已与用户确认，待写实现计划
**关联文档**：`2026-07-23-claudian-personal-planner-design.md`、`2026-07-23-claudian-local-planner-mvp.md`、`2026-07-23-claudian-conversation-v1-design.md`、`2026-07-23-claudian-calendar-readonly-import-design.md`
**视觉草稿**：`.superpowers/brainstorm/1554-1784820502/content/` 下 `01-style-options.html`、`02-board-design.html`、`03-chat-farm-nav.html`、`04-motion-details.html`

---

## 1. 背景与目标

### 1.1 问题
当前 `lib/presentation/` 下的 UI 存在以下问题：
- **主题**：纯 Material 3 默认绿色种子（`lib/main.dart:20`），无自定义主题
- **看板**：`ListTile` + `Chip` 裸组件，无卡片/阴影/圆角；`Today` 分区把所有带 `scheduledAt` 的 open 项都塞进去，标题与逻辑不符；`Upcoming` 硬编码为空列表（`lib/presentation/board_page.dart:30`）
- **对话**：`Card` 气泡勉强可用，确认卡嵌套过深，输入框无装饰，空状态只有一行文字
- **农场**：只有两行纯文字（`lib/presentation/farm_page.dart:16-22`），完全没体现"可爱激励"
- **导航**：Material 3 默认 `NavigationBar`，无自定义样式
- **文案不一致**：MVP 时期英文按钮（`Send`/`Confirm`/`Today`）与 v1 中文回复并存

### 1.2 目标
将 UI 改为"柔和紫语"风格：淡紫主色 + 马卡龙辅助色 + 大圆角卡片 + 柔和阴影 + emoji 图标，提升视觉温度与可用性，同时修复看板逻辑 bug 与文案不一致问题。

### 1.3 非目标
- 不改 `domain` / `application` / `data` 层业务逻辑
- 不扩 `FarmState` 数据模型（见 §6.4）
- 不引入新依赖（`provider`/`go_router` 仍不使用）
- 不做云同步、多日历双向同步

---

## 2. 设计原则

1. **本地优先不变**：所有视觉改动不影响离线可用性
2. **测试驱动**：改文案需同步改测试，保持测试全绿
3. **数据模型零改动**：仅靠现有 `PlannerItem` / `FarmState` 字段渲染
4. **组件可复用**：抽主题常量与可复用组件，避免样式散落
5. **性能优先**：`IndexedStack` 缓存页面，不在 build 中做重计算或副作用

---

## 3. 色彩系统

### 3.1 色板

| 用途 | 名称 | 色值 | 用法 |
|---|---|---|---|
| 主色 | 紫 | `#8B5CF6` | 主按钮、选中态、强调 |
| 主色浅 | 紫-200 | `#C4B5FD` | 未选中圆圈边框、淡背景 |
| 主色极浅 | 紫-50 | `#F3E8FF` | 页面顶部渐变起点、Chip 背景 |
| 粉 | 粉-200 | `#FBCFE8` | 外部日历色条、粉色图标背景 |
| 绿 | 绿-200 | `#BBF7D0` | 已完成色条、绿色图标背景、农场草地 |
| 黄 | 黄-100 | `#FEF3C7` | 日程图标背景、农场阳光 |
| 文字主 | 灰-800 | `#1F2937` | 标题、正文 |
| 文字次 | 灰-500 | `#9CA3AF` | 副标题、时间、占位 |
| 背景 | 灰-50 | `#FAFAFA` | 页面背景 |

### 3.2 渐变

- **页面顶部渐变**（看板/对话）：`linear-gradient(180deg, #F3E8FF 0%, #FAFAFA 40%)`
- **主按钮渐变**：`linear-gradient(135deg, #8B5CF6, #A78BFA)`
- **农场背景渐变**：`linear-gradient(180deg, #DBEAFE 0%, #DCFCE7 60%, #BBF7D0 100%)`

### 3.3 主题实现
修改 `lib/main.dart:20` 的 `ThemeData`：
- `colorSchemeSeed: Colors.deepPurple`（或自定义 `ColorScheme`）
- 自定义 `cardTheme`：圆角 16、阴影 `color: #8B5CF6 @ 6%`
- 自定义 `inputDecorationTheme`：圆角 999、边框淡紫

---

## 4. 看板页面（`lib/presentation/board_page.dart`）

### 4.1 顶部 Header
- 淡紫渐变背景（顶部 40% 高度渐变到页面背景）
- 左侧：日期 + 问候语（`7 月 23 日 · 周三` / `今天 🌸`）
- 右侧：圆形 emoji 头像（🌱）

### 4.2 过滤 Chip
横向滑动 `ChoiceChip` 行：
- 全部（默认选中，主色填充）/ 日程 / 待办 / 已完成
- 点击切换过滤当前显示的项

### 4.3 分区重构（关键改动）

| 分区 | 过滤逻辑 | 左侧色条颜色 |
|---|---|---|
| 今日 | `status == open && scheduledAt != null && scheduledAt` 在今天 0:00~24:00 | 紫 `#8B5CF6` |
| 待办 | `status == open && scheduledAt == null` | 粉 `#F472B6` |
| 即将到来 | `status == open && scheduledAt` 在今天之后（未来 7 天内） | 蓝 `#A5B4FC` |
| 已完成 | `status == completed` | 绿 `#34D399` |

**删除原 `Upcoming` 硬编码空列表**，改为有真实数据的"即将到来"分区。

每个分区标题格式：`{色条} {分区名} · {N} 项`

### 4.4 卡片样式
单条事项卡片：
- 白色背景 + 16px 圆角 + `box-shadow: 0 2px 12px rgba(139,92,246,0.06)`
- 左侧 3px 色条（按类型/状态）
- 左侧 40x40 圆角 12 图标容器，背景按类型渐变，内含 emoji
  - calendar（日程）：黄渐变 + 🏃‍♀️（或按标题动态）
  - todo（待办）：蓝渐变 + 🛒
  - memo（备忘）：绿渐变 + 💡
  - completed：纯绿背景 + ✓
- 中间：标题（14px bold）+ 副标题（12px 灰，`⏰ 今天 20:00 · 日程`）
- 右侧：
  - open 且非只读：22px 圆圈（边框淡紫），点击完成
  - open 且只读：`只读` 小标签（粉背景 `#FCE7F3` + 粉文字 `#DB2777`）
  - completed：22px 紫色填充圆 + 白色 ✓

### 4.5 来源 Chip
保留现有来源标识，但改为更小的圆角标签：
- `外部日历`：紫极浅背景
- `只读`：粉背景（与右侧标签合并，不再重复显示）
- `外部已移除`：灰背景 + 删除线

### 4.6 空状态
每个分区为空时显示：
- 40px emoji 插画（🌸/📝/📅/✨）
- 13px 紫色粗体标题（如 `今天还没有计划`）
- 11px 灰色鼓励文案（如 `去对话页告诉我你想做什么吧～`）

---

## 5. 对话页面（`lib/presentation/chat_page.dart`）

### 5.1 时间分隔
消息列表顶部显示 `今天` 淡紫胶囊标签，居中。

### 5.2 气泡样式
- **用户气泡**：主色渐变背景 `linear-gradient(135deg, #8B5CF6, #A78BFA)` + 白色文字 + 圆角 `16 0 16 16`（右下尖）
- **AI 气泡**：白色背景 + 深色文字 + 圆角 `0 16 16 16`（左下尖）+ 柔阴影
- **AI 头像**：36px 圆形，主色浅渐变背景 + 🌱 emoji
- 最大宽度 75%，`ConstrainedBox`

### 5.3 确认卡（内嵌 AI 气泡内）
- 12px 紫色粗体标签 `✨ 帮你整理好啦，确认一下：`
- 紫极浅背景卡片（12px 圆角）预览事项：图标 + 标题 + 时间
- 双按钮行：取消（灰背景）+ 确认 ✓（主色渐变）

### 5.4 快捷操作 Chip（输入框上方）
横向滑动：
- `➕ 新建待办`：聚焦输入框
- `📅 导入日历`：调用 `controller.importCalendar()`
- `↩️ 撤销`：调用 `controller.undoLast()`

样式：白底 + 紫边框 + 紫文字 + 11px + 999 圆角

### 5.5 输入框
- 胶囊形（999 圆角）白底容器
- 左侧文字输入，右侧 36px 圆形主色渐变发送按钮（➤ 图标）
- 边框 1px 淡紫 + 柔阴影
- 聚焦时边框变亮紫
- 发送中：按钮显示加载旋转图标，禁用

### 5.6 空状态
首次进入（`messages.isEmpty`）：
- 40px 🌱 emoji
- `嗨，我是你的小助手`
- `试试"明晚 8 点健身"`

### 5.7 副作用修复
将 `lib/presentation/chat_page.dart:30` 的 `_scheduleScrollToBottom()` 从 `AnimatedBuilder.builder` 内移出，改为监听 `controller` 的 `addListener`，避免每次重建都注册 `addPostFrameCallback`。

---

## 6. 农场页面（`lib/presentation/farm_page.dart`）

### 6.1 背景
蓝绿渐变（天空 → 草地）+ 装饰云朵 emoji（☁️ 左上、☁️ 右下，opacity 0.5-0.6）

### 6.2 顶部标题
- `🌻 我的小农场`（20px 绿色粗体）
- `完成任务，陪作物一起长大～`（12px 浅绿）

### 6.3 作物展示
- 80px 大 emoji，按 `growthStage` 映射：
  - 0：🌰（种子）
  - 1：🌱（嫩芽）
  - 2：🌿（小苗）
  - 3：🌸（花苞）
  - 4+：🌻（向日葵）
- 阶段名称（14px 绿色粗体）：`种子`/`小嫩芽`/`小苗`/`花苞`/`向日葵`
- 升级提示（12px 浅绿）：`再完成 N 项就可以升级啦！` 或 `已经是最高阶段啦～`

### 6.4 三属性卡片（纯 UI 派生，不改模型）

依据用户决策，**不扩展 `FarmState`**，三属性由现有数据派生：

| 属性 | 图标 | 数值来源 | 颜色 |
|---|---|---|---|
| 阳光 | ☀️ | 当前快照中 `type == calendar && status == completed` 的数量 | 黄 `#D97706` |
| 水分 | 💧 | 当前快照中 `type == todo && status == completed` 的数量 | 蓝 `#0284C7` |
| 养分 | 🌟 | `farm.nutrients`（现有字段） | 金 `#CA8A04` |

三张毛玻璃卡片（`rgba(255,255,255,0.7)` + `backdrop-filter: blur(10px)`）横向排列，每张含图标 + 名称 + 数值。

### 6.5 成长进度条
- 背景 `rgba(255,255,255,0.7)` 毛玻璃卡片
- 标题 `🌿 成长进度` + 右侧 `N / 3`
- 8px 高进度条，`#BBF7D0` 背景，`linear-gradient(90deg, #22C55E, #4ADE80)` 填充
- 宽度 = `nutrients / 3 * 100%`

### 6.6 本周成就
毛玻璃卡片显示：`🎉 本周完成了 N 项任务` + 鼓励副文案

### 6.7 空农场
`farm.isVisible == false` 或 `growthStage == 0 && nutrients == 0`：
- 大种子 emoji 🌰
- `完成任务开始种地吧～`

---

## 7. 底部导航栏（`lib/presentation/planner_shell.dart`）

### 7.1 样式
- 悬浮胶囊：白底 + 999 圆角 + `box-shadow: 0 -2px 16px rgba(139,92,246,0.1)` + 1px 淡紫边框
- 三个目的地：看板 📋 / 对话 💬 / 农场 🌻
- 选中项：40px 圆形主色渐变背景 + 白色 emoji + 紫色粗体标签
- 未选中项：40px 圆形紫极浅背景 + emoji（opacity 0.7）+ 灰色标签

### 7.2 页面缓存
用 `IndexedStack(index: index, children: [BoardPage, ChatPage, FarmPage])` 替换当前每次 build 都构造 3 个 page 的写法（`lib/presentation/planner_shell.dart:21-25`），避免未显示页持续重建。

### 7.3 转场
页面切换 `FadeTransition` 200ms easeOut。

---

## 8. 动效规范

### 8.1 转场
- 页面切换：FadeTransition 200ms easeOut
- 导航选中项：背景透明 → 淡紫圆，240ms easeInOut

### 8.2 卡片交互
- **完成事项**：点圆圈 → 填充紫色勾号 + `scale(0.8→1.0)` 180ms → 卡片渐隐下移到已完成区 240ms
- **按下反馈**：`scale(0.97)` 100ms
- **长按 500ms**：弹出快捷菜单（编辑/复制/删除），`ScaleTransition` 0.8→1.0 150ms + 淡黑色 overlay

### 8.3 对话
- **新气泡入场**：SlideTransition 下方 8px + FadeIn，240ms
- **自动滚动**：保留 160ms easeOut 滚到底
- **确认卡展开**：`expand` 180ms
- **输入框聚焦**：边框淡紫渐变发光 200ms

### 8.4 农场
- **进度条增长**：300ms easeOut 平滑动画
- **升级瞬间**：作物 `scale 1.0→1.2→1.0` 弹性 400ms + 粒子飘散（✨⭐💫）
- **属性变化**：数字跳动 + 短暂高亮淡紫 200ms
- **升级 Toast**：`🎉 小嫩芽升级啦！` 顶部显示 2 秒淡出

### 8.5 操作反馈 Toast
- 底部短暂反馈：`✓ 已完成` / `✓ 已撤销` / `✗ 保存失败`
- 2 秒后淡出，不打断流程

---

## 9. 文案统一（关键改动）

依据用户决策，**统一为中文 + 同步改测试**。

### 9.1 需修改的文案

| 文件 | 原文案 | 新文案 |
|---|---|---|
| `lib/presentation/board_page.dart` | `'Today'` / `'Upcoming'` / `'Inbox'` / `'Completed'` | `'今日'` / `'即将到来'` / `'待办'` / `'已完成'` |
| `lib/presentation/chat_page.dart` | `'Send'`（若残留） | `'发送'` |
| `lib/presentation/chat_page.dart` | `'Confirm'`（若残留） | `'确认'` |

### 9.2 需同步修改的测试

| 测试文件 | 需改动查找 |
|---|---|
| `test/smoke_test.dart` | `find.text('Today')` → `find.text('今日')` |
| `test/presentation/chat_page_test.dart` | `find.text('Send')` → `find.text('发送')`；`find.text('Confirm')` → `find.text('确认')` |
| `test/presentation/chat_page_conversation_test.dart` | 已是中文，无需改 |
| `test/presentation/board_external_event_test.dart` | `find.text('外部日历')` / `find.text('只读')` 保持；`find.widgetWithText(TextButton, '完成')` 需确认是否改组件类型 |
| `integration_test/planner_flow_test.dart` | `find.text('Send')`/`'Confirm'`/`'Complete'`/`'Undo'` → 中文 |

**必须保留的 Agent 回复文案**（测试硬编码，不可改）：
- `'已加入你的计划。'`
- `'这条计划已经存在，我没有重复创建。'`
- `'已取消，没有写入计划。'`
- `'我刚才没有处理成功，请换个说法再试一次。'`

---

## 10. 约束与兼容

### 10.1 数据模型约束（不可违反）
- `PlannerItem` 字段全部保留：`type` / `status` / `scheduledAt` / `externalSourceId` / `isReadOnly` / `externalRemovedAt` 等
- `FarmState` 字段不变：`nutrients` / `growthStage` / `isVisible`
- `FarmState.rewardForCompletion()` 规则不变
- `isReadOnly == true` 的事项：不显示完成按钮、不可编辑、不可删除、不触发农场奖励
- `externalRemovedAt != null` 的事件：保留记录，不可静默删除

### 10.2 Controller API 约束（必须沿用）
- `PlannerSnapshot get snapshot`
- `List<ConversationMessage> get messages`
- `bool get isSendingMessage` / `bool get isConfirmingDraft`
- `String? lastImportMessage`
- 方法：`submitMessage` / `confirmDraft` / `cancelDraft` / `complete` / `undoLast` / `importCalendar`

### 10.3 性能约束
- `IndexedStack` 缓存三页，避免重建
- 对话页滚动逻辑改 `addListener`，不依赖 build 副作用
- 列表用 `ListView.builder`，不一次性构造所有卡片

---

## 11. 测试策略

### 11.1 单元/Widget 测试
- 更新现有测试的文案查找（见 §9.2）
- 新增 `theme_test.dart`：验证 `ThemeData` 主色为紫、卡片圆角 16
- 新增 `board_filter_test.dart`：验证今日/即将到来/待办/已完成四分区过滤逻辑正确
- 新增 `farm_derived_attributes_test.dart`：验证阳光/水分派生数值正确

### 11.2 交互测试
- 完成事项：点圆圈 → 卡片移到已完成区
- 长按菜单：弹出 + 点击删除
- 过滤 Chip：切换过滤显示对应项
- 空状态：各分区空时显示对应插画

### 11.3 回归测试
- 运行 `flutter test` 全绿
- 运行 `flutter analyze` 无 error
- 运行 `flutter build linux --debug --no-pub` 成功

---

## 12. 实现顺序建议

1. **主题与色彩**：改 `main.dart` 的 `ThemeData`，抽 `lib/presentation/theme.dart` 常量
2. **导航壳**：`planner_shell.dart` 改 `IndexedStack` + 胶囊导航
3. **看板页**：分区重构 + 卡片样式 + 过滤 Chip + 空状态
4. **对话页**：气泡样式 + 确认卡 + 快捷 Chip + 输入框 + 修副作用
5. **农场页**：背景 + 作物 + 三属性 + 进度条
6. **动效**：转场 + 卡片交互 + 农场升级
7. **文案统一**：改 UI 文案 + 同步改测试
8. **测试**：更新现有 + 新增覆盖

每步完成后 `flutter test` + `flutter analyze` 验证。
