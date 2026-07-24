# Claudian LLM 设置与降级提示设计

**日期**：2026-07-23
**状态**：设计已与用户确认方向，待写实现计划
**关联文档**：`2026-07-23-claudian-deepseek-provider-design.md`、`2026-07-23-claudian-model-v0-design.md`、`2026-07-23-claudian-ui-soft-purple-design.md`
**前提**：DeepSeek 已接入为默认 provider，OpenAI 客户端已保留。本设计不新增 provider，聚焦 key 管理 UI + 运行时切换 + 降级提示。

---

## 1. 背景与目标

### 1.1 现状
- DeepSeek 是默认 provider，走 `Platform.environment['DEEPSEEK_API_KEY']` 读 key（[planner_factory.dart:40](file:///workspace/hj_time/apps/claudian_planner/lib/data/planner_factory.dart)）
- `FallbackConversationInterpreter` 包裹 DeepSeek + LocalRuleInterpreter，失败静默回退（[fallback_conversation_interpreter.dart](file:///workspace/hj_time/apps/claudian_planner/lib/application/fallback_conversation_interpreter.dart)）
- `PlannerController.interpreter` 是 final 字段，启动时装配，运行时不可切换（[planner_controller.dart:22](file:///workspace/hj_time/apps/claudian_planner/lib/application/planner_controller.dart)）
- `flutter_secure_storage` 已用于存 AES 加密 key（[planner_factory.dart:23-34](file:///workspace/hj_time/apps/claudian_planner/lib/data/planner_factory.dart)）

### 1.2 问题
- 终端用户无法在 app 内配置 API key，只能靠环境变量
- 模型失败静默回退本地，用户感知不到"现在用的是本地规则不是大模型"
- 无法在运行时切换 provider（如临时切到仅本地模式）

### 1.3 目标
1. 新增设置页，用户可在 app 内配置 DeepSeek / OpenAI key，并选择 provider
2. Key 用 `flutter_secure_storage` 加密存储，优先级：secure storage > 环境变量 > 空
3. 运行时切换 provider，不重建 controller、不丢数据
4. 模型降级时对话页顶部显示提示条

### 1.4 非目标
- 不新增 provider client（不接通义千问 / Anthropic / Gemini）
- 不做多用户 / 云同步 key
- 不做 key 加密导入导出
- 不做用量统计 / 计费提示

---

## 2. 设计原则

1. **本地优先不变**：无 key 时自动回退本地规则，应用照常可用
2. **Key 安全**：只存 secure storage，不写代码/日志/提交/错误信息
3. **运行时切换零数据丢失**：只换 interpreter，service/repository/farm 状态全保留
4. **降级可见但不打扰**：提示条非阻塞，用户可继续对话
5. **UI 一致**：设置页沿用"柔和紫语"视觉风格（见 UI 改版 spec）

---

## 3. Key 存储层

### 3.1 新增 `lib/data/api_key_store.dart`

```dart
class ApiKeyStore {
  ApiKeyStore({required this.storage});
  final FlutterSecureStorage storage;

  static const _keyDeepSeek = 'claudian_deepseek_key';
  static const _keyOpenAI = 'claudian_openai_key';

  Future<String?> readDeepSeekKey() async {
    final stored = await storage.read(key: _keyDeepSeek);
    return stored ?? Platform.environment['DEEPSEEK_API_KEY'];
  }

  Future<String?> readOpenAIKey() async {
    final stored = await storage.read(key: _keyOpenAI);
    return stored ?? Platform.environment['OPENAI_API_KEY'];
  }

  Future<void> writeDeepSeekKey(String? value) async {
    if (value == null || value.isEmpty) {
      await storage.delete(key: _keyDeepSeek);
    } else {
      await storage.write(key: _keyDeepSeek, value: value);
    }
  }

  Future<void> writeOpenAIKey(String? value) async {
    if (value == null || value.isEmpty) {
      await storage.delete(key: _keyOpenAI);
    } else {
      await storage.write(key: _keyOpenAI, value: value);
    }
  }
}
```

读取优先级：secure storage → 环境变量 → null（触发回退本地）。

### 3.2 测试
`test/data/api_key_store_test.dart`：用内存 map mock `FlutterSecureStorage`（需抽象或用 `MockSharedPreferences` 模式），验证读写删除 + 环境变量回退。

---

## 4. Provider 配置与运行时切换

### 4.1 Provider 枚举

新增 `lib/application/provider_selection.dart`：

```dart
enum ClaudianProvider {
  deepseek,  // 默认
  openai,
  localOnly; // 仅本地规则，不调远端

  String get label => switch (this) {
    ClaudianProvider.deepseek => 'DeepSeek',
    ClaudianProvider.openai => 'OpenAI',
    ClaudianProvider.localOnly => '仅本地',
  };

  String get emoji => switch (this) {
    ClaudianProvider.deepseek => '🐳',
    ClaudianProvider.openai => '🤖',
    ClaudianProvider.localOnly => '🏠',
  };
}
```

用户选择的 provider 也存 secure storage，key 名 `claudian_selected_provider`。

### 4.2 Interpreter 工厂函数

新增 `lib/application/interpreter_factory.dart`：

```dart
ConversationInterpreter buildInterpreter({
  required ClaudianProvider provider,
  required ApiKeyStore keyStore,
}) {
  final local = LocalRuleInterpreter(parser: DraftParser());

  switch (provider) {
    case ClaudianProvider.localOnly:
      return local;
    case ClaudianProvider.deepseek:
      return FallbackConversationInterpreter(
        primary: OpenAiConversationInterpreter(
          client: DeepSeekChatClient(
            apiKeyProvider: () => keyStore.readDeepSeekKey(),
            model: DeepSeekChatClient.modelFromEnvironment(Platform.environment),
          ),
        ),
        fallback: local,
      );
    case ClaudianProvider.openai:
      return FallbackConversationInterpreter(
        primary: OpenAiConversationInterpreter(
          client: OpenAiResponsesClient(
            apiKeyProvider: () => keyStore.readOpenAIKey(),
          ),
        ),
        fallback: local,
      );
  }
}
```

### 4.3 Controller 改造

`PlannerController` 的 `interpreter` 字段从 `final` 改为可变，新增方法：

```dart
ConversationInterpreter _interpreter;
ConversationInterpreter get interpreter => _interpreter;

void replaceInterpreter(ConversationInterpreter next) {
  _interpreter = next;
  notifyListeners();
}
```

构造函数参数 `interpreter` 赋值给 `_interpreter`。其余不变。

### 4.4 Fallback 改造

`FallbackConversationInterpreter` 新增降级标志：

```dart
class FallbackConversationInterpreter implements ConversationInterpreter {
  FallbackConversationInterpreter({required this.primary, required this.fallback});
  final ConversationInterpreter primary;
  final ConversationInterpreter fallback;

  bool _lastCallFallback = false;
  bool get lastCallFallback => _lastCallFallback;

  @override
  Future<ConversationInterpretation> interpret({...}) async {
    try {
      final result = await primary.interpret(...);
      _lastCallFallback = false;
      return result;
    } catch (_) {
      _lastCallFallback = true;
      return fallback.interpret(...);
    }
  }
}
```

### 4.5 Controller 透传导度状态

```dart
bool get isDegraded {
  final interp = _interpreter;
  return interp is FallbackConversationInterpreter && interp.lastCallFallback;
}
```

### 4.6 启动装配（`planner_factory.dart` 改造）

```dart
Future<PlannerController> createPlannerController() async {
  // ... 现有 repository 初始化不变 ...

  final keyStore = ApiKeyStore(storage: FlutterSecureStorage());
  final provider = await _loadSelectedProvider(keyStore);
  final interpreter = buildInterpreter(provider: provider, keyStore: keyStore);

  final controller = PlannerController(
    // ...
    interpreter: interpreter,
    keyStore: keyStore,  // 新增，供设置页使用
  );
  return controller;
}
```

`PlannerController` 新增 `final ApiKeyStore keyStore` 字段，供设置页直接访问。

---

## 5. 设置页 UI

### 5.1 入口

看板页 Header 右上角的 🌱 头像改为可点击，`Navigator.push` 进入设置页。不加底部导航 tab，保持三 tab 不变。

### 5.2 页面结构

`lib/presentation/settings_page.dart`，StatefulWidget：

**AppBar**：透明背景 + 返回按钮 + 标题 `设置`

**分区 1：模型服务**
- 标题行：`🤖 模型服务`
- 三个 provider 选项（`RadioListTile` 风格，但用紫色卡片样式）：
  - 🐳 DeepSeek（默认选中）
  - 🤖 OpenAI
  - 🏠 仅本地
- 每个选项：emoji + label + 副标题（如 `中文友好，成本可控` / `GPT 系列模型` / `离线可用，无远端调用`）
- 选中时左侧紫色圆点 + 紫色边框

**分区 2：API Key**
- 标题行：`🔑 API Key`
- 根据 selected provider 显示对应 key 输入框：
  - DeepSeek 选中 → 显示 DeepSeek key 输入框
  - OpenAI 选中 → 显示 OpenAI key 输入框
  - 仅本地 → 显示提示 `仅本地模式无需配置 Key`
- 输入框：密码态（obscureText）+ 右侧眼睛图标切换显示
- 底部按钮：`保存`（紫色渐变 FilledButton）
- 保存成功后显示 SnackBar `✓ Key 已保存`
- 已有 key 时显示 `已配置` 状态（不回显 key 内容，只显示 `••••••••` + `清除` 按钮）

**分区 3：当前状态**
- 标题行：`📊 当前状态`
- 显示当前 provider + 是否降级：
  - 正常：`✓ DeepSeek 已连接`（绿色）
  - 降级：`⚠️ 模型不可用，已降级为本地模式`（黄色）
  - 仅本地：`🏠 本地规则模式`（灰色）

**分区 4：关于**
- 版本号 `Claudian Planner v0.6`
- 隐私说明 `Key 仅本地加密存储，不上传任何服务器。日程内容发送给所选模型服务用于理解你的意图。`

### 5.3 保存逻辑

```dart
Future<void> _save() async {
  final provider = _selectedProvider;
  await _writeSelectedProvider(provider);
  switch (provider) {
    case ClaudianProvider.deepseek:
      await widget.controller.keyStore.writeDeepSeekKey(_deepseekKey);
    case ClaudianProvider.openai:
      await widget.controller.keyStore.writeOpenAIKey(_openaiKey);
    case ClaudianProvider.localOnly:
      break;
  }
  final interpreter = buildInterpreter(provider: provider, keyStore: widget.controller.keyStore);
  widget.controller.replaceInterpreter(interpreter);
  // SnackBar 反馈
}
```

### 5.4 运行时切换流程

```
用户选 provider → 填 key → 点保存
  → ApiKeyStore 写入 secure storage
  → buildInterpreter 构建新 interpreter
  → controller.replaceInterpreter(interpreter)
  → controller.notifyListeners()
  → 对话页 / 看板页 AnimatedBuilder 刷新
```

数据（items / farm / messages）不受影响，因为 service/repository 未变。

---

## 6. 对话页降级提示

### 6.1 提示条

`lib/presentation/chat_page.dart` 顶部，在 `Column.children` 最前面：

```dart
if (controller.isDegraded)
  Container(
    margin: EdgeInsets.only(bottom: 8),
    padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
    decoration: BoxDecoration(
      color: Color(0xFFFEF3C7), // 黄-100
      borderRadius: BorderRadius.circular(12),
    ),
    child: Row(
      children: [
        Text('⚠️', style: TextStyle(fontSize: 14)),
        SizedBox(width: 8),
        Expanded(
          child: Text(
            '模型不可用，已降级为本地规则模式',
            style: TextStyle(fontSize: 12, color: Color(0xFF92400E)), // 黄-800
          ),
        ),
      ],
    ),
  ),
```

### 6.2 触发时机
`isDegraded` 在每次 `interpret()` 调用后更新。`AnimatedBuilder` 监听 controller，消息列表刷新时提示条同步显示/隐藏。

### 6.3 非阻塞
提示条只是信息展示，不阻止用户继续发消息。用户发下一条消息时，若模型恢复，提示条自动消失（`lastCallFallback` 重置为 false）。

---

## 7. 约束与兼容

### 7.1 不可违反
- **写入必须经过用户确认**：`submitMessage` 永不写库，只 `confirmDraft` 写。LLM 输出只能是 DraftReady / NeedsClarification。
- **缺 key / 失败自动回退本地**：FallbackConversationInterpreter 保留，无 key 时 primary 抛 StateError，fallback 接管。
- **Key 不写代码/日志/提交/错误信息**：错误只说 "is not configured"，不回显 key。
- **时间含糊必须追问，不编造小时**：system prompt 沿用现有 `_instructions`。
- **CLI 共享 application 层**：`bin/claudian.dart` 走同一套 interpreter，设置页改动不影响 CLI（CLI 继续用环境变量）。

### 7.2 向后兼容
- 环境变量 `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` 继续生效（secure storage 为空时回退环境变量）
- 未配置任何 key 时，应用启动后默认走 DeepSeek → 无 key 报错 → 回退本地，行为与当前一致
- 现有测试不破坏（`interpreter` 字段改可变不影响构造函数签名）

---

## 8. 测试策略

### 8.1 新增测试
| 测试文件 | 覆盖内容 |
|---|---|
| `test/data/api_key_store_test.dart` | 读写删除 key + 环境变量回退优先级 |
| `test/application/interpreter_factory_test.dart` | 三种 provider 各自构建正确 interpreter 类型 |
| `test/application/fallback_degraded_test.dart` | primary 成功 → lastCallFallback=false；primary 抛错 → lastCallFallback=true |
| `test/application/planner_controller_replace_interpreter_test.dart` | replaceInterpreter 后新 interpreter 生效 + notifyListeners 触发 |
| `test/presentation/settings_page_test.dart` | 切换 provider + 保存 key + 调用 replaceInterpreter |

### 8.2 回归
- 现有 `fallback_conversation_interpreter_test.dart`：构造函数从 `const` 改为普通构造（加了可变字段），需确认测试仍通过
- 现有 `planner_controller_test.dart`：`interpreter` 从 final 改可变，需确认测试仍通过
- 全量 `flutter test` 绿 + `dart analyze` 无错

---

## 9. 实现顺序建议

1. **Key 存储层**：`api_key_store.dart` + 测试
2. **Provider 枚举 + interpreter 工厂**：`provider_selection.dart` + `interpreter_factory.dart` + 测试
3. **Fallback 降级标志**：改 `fallback_conversation_interpreter.dart` + 测试
4. **Controller 改造**：`interpreter` 改可变 + `replaceInterpreter` + `isDegraded` + `keyStore` 字段 + 测试
5. **planner_factory 装配**：接 ApiKeyStore + provider 选择
6. **设置页 UI**：`settings_page.dart` + 测试
7. **看板页入口**：头像改可点击
8. **对话页降级提示条**：`chat_page.dart` 顶部加提示
9. **全量验证**：`flutter test` + `dart analyze`

每步完成后 `flutter test` + `dart analyze` 验证。
