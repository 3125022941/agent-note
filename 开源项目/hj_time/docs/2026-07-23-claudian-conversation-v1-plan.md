# Claudian Conversation v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade Claudian Planner's chat page from a command-like confirmation screen into a visible local conversation loop with user bubbles, assistant replies, embedded confirmation cards, safer save feedback, and broader Chinese parsing.

**Architecture:** Keep the app local-first and model-free for this release. Introduce small pure-Dart conversation models and a `ConversationInterpreter` interface, then implement `LocalRuleInterpreter` on top of improved local parsing; `PlannerController` owns conversation state and all writes still go through `PlannerService` confirmation. `ChatPage` becomes a renderer for message bubbles and embedded confirmation cards, with no repository access.

**Tech Stack:** Flutter/Dart, existing `flutter_test`, existing encrypted repository, existing `PlannerService`, no OpenAI API and no remote network call in this release.

## Global Constraints

- Work in an isolated branch/worktree during execution; do not implement directly on a dirty main workspace.
- Application code lives under `hj_time/apps/claudian_planner`.
- Project documentation lives under `hj_time/docs`.
- Do not send planner content to any model API or remote service in this release.
- All writes still require explicit confirmation.
- Conversation UI must show user messages immediately after send.
- Agent replies must be visible as chat bubbles for parsed drafts, clarification, save success, cancel, and save failure.
- Duplicate draft confirmation must not throw a Flutter runtime unhandled exception.
- Existing board, farm, CLI, local notification, encrypted storage, and `.ics` import behavior must keep passing tests.
- Use TDD: every task starts with a failing focused test, then minimal implementation, then verification, then commit.

---

## File Structure

```text
hj_time/apps/claudian_planner/lib/application/conversation_message.dart
  New immutable chat message model with role, text, timestamp, and optional draft.

hj_time/apps/claudian_planner/lib/application/conversation_interpreter.dart
  New interface for interpreting user text into assistant text plus optional draft.

hj_time/apps/claudian_planner/lib/application/local_rule_interpreter.dart
  New local interpreter that wraps DraftParser and turns parse results into conversational replies.

hj_time/apps/claudian_planner/lib/application/draft_parser.dart
  Extend deterministic Chinese parsing rules without adding network/model calls.

hj_time/apps/claudian_planner/lib/application/planner_controller.dart
  Replace single pending-draft-only conversation state with message list, send state, confirmation state, and user-visible error replies.

hj_time/apps/claudian_planner/lib/data/planner_factory.dart
  Wire LocalRuleInterpreter into PlannerController.

hj_time/apps/claudian_planner/lib/presentation/chat_page.dart
  Render scrollable message bubbles and embedded confirmation card; send empty text as no-op.

hj_time/apps/claudian_planner/test/application/conversation_message_test.dart
hj_time/apps/claudian_planner/test/application/local_rule_interpreter_test.dart
hj_time/apps/claudian_planner/test/application/draft_parser_chinese_test.dart
hj_time/apps/claudian_planner/test/application/planner_controller_conversation_test.dart
hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart
  New focused test coverage for conversation v1.
```

## Task 1: Add conversation message and interpreter contracts

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/conversation_message.dart`
- Create: `hj_time/apps/claudian_planner/lib/application/conversation_interpreter.dart`
- Test: `hj_time/apps/claudian_planner/test/application/conversation_message_test.dart`

**Interfaces:**
- Produces `enum ConversationRole { user, assistant, system }`.
- Produces `class ConversationMessage` with fields `id`, `role`, `text`, `createdAt`, `DraftReady? draft`, and getters `isUser`, `isAssistant`.
- Produces `class ConversationInterpretation` with fields `assistantText`, `DraftReady? draft`.
- Produces `abstract class ConversationInterpreter { Future<ConversationInterpretation> interpret({required String userText, required DateTime now, required String timeZone}); }`.

- [ ] **Step 1: Write the failing model test**

Create `hj_time/apps/claudian_planner/test/application/conversation_message_test.dart`:

```dart
import 'package:claudian_planner/application/conversation_message.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('conversation message identifies sender role', () {
    final user = ConversationMessage(
      id: 'message-1',
      role: ConversationRole.user,
      text: '明天下午三点买药',
      createdAt: DateTime.utc(2026, 7, 23, 8),
      draft: null,
    );

    final assistant = ConversationMessage(
      id: 'message-2',
      role: ConversationRole.assistant,
      text: '我理解为：明天下午 3:00 买药。请确认。',
      createdAt: DateTime.utc(2026, 7, 23, 8, 1),
      draft: null,
    );

    expect(user.isUser, isTrue);
    expect(user.isAssistant, isFalse);
    expect(assistant.isUser, isFalse);
    expect(assistant.isAssistant, isTrue);
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/application/conversation_message_test.dart
```

Expected: FAIL because `conversation_message.dart` does not exist.

- [ ] **Step 3: Implement conversation message model**

Create `hj_time/apps/claudian_planner/lib/application/conversation_message.dart`:

```dart
import 'draft_parser.dart';

enum ConversationRole { user, assistant, system }

class ConversationMessage {
  const ConversationMessage({
    required this.id,
    required this.role,
    required this.text,
    required this.createdAt,
    required this.draft,
  });

  final String id;
  final ConversationRole role;
  final String text;
  final DateTime createdAt;
  final DraftReady? draft;

  bool get isUser => role == ConversationRole.user;
  bool get isAssistant => role == ConversationRole.assistant;
}
```

- [ ] **Step 4: Implement interpreter contract**

Create `hj_time/apps/claudian_planner/lib/application/conversation_interpreter.dart`:

```dart
import 'draft_parser.dart';

class ConversationInterpretation {
  const ConversationInterpretation({required this.assistantText, this.draft});

  final String assistantText;
  final DraftReady? draft;
}

abstract class ConversationInterpreter {
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  });
}
```

- [ ] **Step 5: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/application/conversation_message.dart lib/application/conversation_interpreter.dart test/application/conversation_message_test.dart && flutter test test/application/conversation_message_test.dart
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/conversation_message.dart hj_time/apps/claudian_planner/lib/application/conversation_interpreter.dart hj_time/apps/claudian_planner/test/application/conversation_message_test.dart
git commit -m "feat: add conversation message contracts"
```

## Task 2: Extend deterministic Chinese draft parsing

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/application/draft_parser.dart`
- Test: `hj_time/apps/claudian_planner/test/application/draft_parser_chinese_test.dart`

**Interfaces:**
- Consumes existing `DraftParser.parse(String message, DateTime now, String timeZone)`.
- Produces support for:
  - `明天下午三点买药` -> calendar tomorrow 15:00, title `买药`.
  - `今晚 8 点健身` -> calendar today 20:00, title `健身`.
  - `下周一 10 点开会` -> calendar next Monday 10:00, title `开会`.
  - `帮我记一下护照在抽屉里` -> memo, title `护照在抽屉里`.
  - `买菜` -> todo, title `买菜`.
  - `提醒我明天交房租` -> `NeedsClarification` asking for concrete time.
  - `明天上午开会` -> `NeedsClarification` asking for concrete hour.

- [ ] **Step 1: Write failing parser tests**

Create `hj_time/apps/claudian_planner/test/application/draft_parser_chinese_test.dart`:

```dart
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final parser = DraftParser();
  final now = DateTime(2026, 7, 23, 9); // Thursday.

  DraftReady ready(String text) =>
      parser.parse(text, now, 'Asia/Shanghai') as DraftReady;

  test('parses tomorrow afternoon Chinese hour', () {
    final item = ready('明天下午三点买药').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '买药');
    expect(item.scheduledAt, DateTime(2026, 7, 24, 15));
    expect(item.timeZone, 'Asia/Shanghai');
  });

  test('parses tonight numeric hour as evening', () {
    final item = ready('今晚 8 点健身').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '健身');
    expect(item.scheduledAt, DateTime(2026, 7, 23, 20));
  });

  test('parses next Monday with numeric hour', () {
    final item = ready('下周一 10 点开会').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '开会');
    expect(item.scheduledAt, DateTime(2026, 7, 27, 10));
  });

  test('parses remember phrase as memo', () {
    final item = ready('帮我记一下护照在抽屉里').item;

    expect(item.type, ItemType.memo);
    expect(item.title, '护照在抽屉里');
    expect(item.scheduledAt, isNull);
  });

  test('defaults short plain text to todo', () {
    final item = ready('买菜').item;

    expect(item.type, ItemType.todo);
    expect(item.title, '买菜');
    expect(item.scheduledAt, isNull);
  });

  test('asks for concrete time when reminder date has no hour', () {
    final result = parser.parse('提醒我明天交房租', now, 'Asia/Shanghai');

    expect(result, isA<NeedsClarification>());
    expect((result as NeedsClarification).question, contains('具体时间'));
  });

  test('asks for concrete hour when morning has no hour', () {
    final result = parser.parse('明天上午开会', now, 'Asia/Shanghai');

    expect(result, isA<NeedsClarification>());
    expect((result as NeedsClarification).question, contains('几点'));
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/application/draft_parser_chinese_test.dart
```

Expected: FAIL because current parser does not support these natural Chinese forms.

- [ ] **Step 3: Implement minimal parser helpers**

Modify `hj_time/apps/claudian_planner/lib/application/draft_parser.dart` by adding helper methods inside `DraftParser` before `_item`:

```dart
  int? _parseChineseHour(String raw) {
    final normalized = raw.trim();
    final numeric = RegExp(r'^\d{1,2}$').firstMatch(normalized);
    if (numeric != null) return int.parse(normalized);
    const map = {
      '零': 0,
      '一': 1,
      '二': 2,
      '两': 2,
      '三': 3,
      '四': 4,
      '五': 5,
      '六': 6,
      '七': 7,
      '八': 8,
      '九': 9,
      '十': 10,
      '十一': 11,
      '十二': 12,
    };
    return map[normalized];
  }

  int _applyPeriod(String period, int hour) {
    if ((period == '下午' || period == '晚上' || period == '今晚') &&
        hour < 12) {
      return hour + 12;
    }
    return hour;
  }

  DateTime _dateOnly(DateTime value) => DateTime(value.year, value.month, value.day);

  int? _weekdayIndex(String chinese) => const {
        '一': DateTime.monday,
        '二': DateTime.tuesday,
        '三': DateTime.wednesday,
        '四': DateTime.thursday,
        '五': DateTime.friday,
        '六': DateTime.saturday,
        '日': DateTime.sunday,
        '天': DateTime.sunday,
      }[chinese];
```

- [ ] **Step 4: Add high-frequency parsing rules before the existing final clarification**

In `DraftParser.parse`, after the existing dated-regex block and before the final `NeedsClarification`, insert:

```dart
    final remember = RegExp(r'^(?:帮我)?记一下(.+)$').firstMatch(text);
    if (remember != null) {
      final title = remember.group(1)!.trim();
      if (title.isNotEmpty) {
        return DraftReady(_item(title, ItemType.memo, null, null, now));
      }
    }

    final tomorrowPeriod = RegExp(
      r'^明天(上午|下午|晚上)?([一二两三四五六七八九十]{1,2}|\d{1,2})点?(.+)$',
    ).firstMatch(text);
    if (tomorrowPeriod != null) {
      final period = tomorrowPeriod.group(1) ?? '';
      final parsedHour = _parseChineseHour(tomorrowPeriod.group(2)!);
      final title = tomorrowPeriod.group(3)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final hour = _applyPeriod(period, parsedHour);
        if (hour <= 23) {
          final date = _dateOnly(now).add(const Duration(days: 1));
          return DraftReady(
            _item(
              title,
              ItemType.calendar,
              DateTime(date.year, date.month, date.day, hour),
              timeZone,
              now,
            ),
          );
        }
      }
    }

    final tonight = RegExp(
      r'^今晚\s*([一二两三四五六七八九十]{1,2}|\d{1,2})\s*点\s*(.+)$',
    ).firstMatch(text);
    if (tonight != null) {
      final parsedHour = _parseChineseHour(tonight.group(1)!);
      final title = tonight.group(2)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final hour = _applyPeriod('今晚', parsedHour);
        if (hour <= 23) {
          return DraftReady(
            _item(title, ItemType.calendar, DateTime(now.year, now.month, now.day, hour), timeZone, now),
          );
        }
      }
    }

    final nextWeek = RegExp(
      r'^下周([一二三四五六日天])\s*([一二两三四五六七八九十]{1,2}|\d{1,2})\s*点\s*(.+)$',
    ).firstMatch(text);
    if (nextWeek != null) {
      final targetWeekday = _weekdayIndex(nextWeek.group(1)!)!;
      final parsedHour = _parseChineseHour(nextWeek.group(2)!);
      final title = nextWeek.group(3)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final daysUntil = (targetWeekday - now.weekday + 7) % 7;
        final date = _dateOnly(now).add(Duration(days: daysUntil == 0 ? 7 : daysUntil));
        return DraftReady(
          _item(title, ItemType.calendar, DateTime(date.year, date.month, date.day, parsedHour), timeZone, now),
        );
      }
    }

    if (RegExp(r'^明天(?:上午|下午|晚上).+').hasMatch(text)) {
      return const NeedsClarification('请告诉我是几点，例如“明天上午 9 点开会”。');
    }

    if (RegExp(r'^提醒我明天.+').hasMatch(text)) {
      return const NeedsClarification('请告诉我提醒的具体时间，例如“明天 9 点提醒我交房租”。');
    }

    if (!text.contains(' ') && text.length <= 20) {
      return DraftReady(_item(text, ItemType.todo, null, null, now));
    }
```

If `dart format` expands long lines, keep the formatted result.

- [ ] **Step 5: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/application/draft_parser.dart test/application/draft_parser_chinese_test.dart && flutter test test/application/draft_parser_chinese_test.dart test/application/draft_parser_test.dart
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/draft_parser.dart hj_time/apps/claudian_planner/test/application/draft_parser_chinese_test.dart
git commit -m "feat: broaden local Chinese draft parsing"
```

## Task 3: Add LocalRuleInterpreter conversation replies

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/local_rule_interpreter.dart`
- Test: `hj_time/apps/claudian_planner/test/application/local_rule_interpreter_test.dart`

**Interfaces:**
- Consumes `DraftParser`, `ConversationInterpreter`, `ConversationInterpretation`, `DraftReady`, `NeedsClarification`.
- Produces `LocalRuleInterpreter({required DraftParser parser})`.
- Produces assistant reply text for ready drafts and clarification requests.

- [ ] **Step 1: Write failing interpreter tests**

Create `hj_time/apps/claudian_planner/test/application/local_rule_interpreter_test.dart`:

```dart
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late LocalRuleInterpreter interpreter;
  final now = DateTime(2026, 7, 23, 9);

  setUp(() {
    interpreter = LocalRuleInterpreter(parser: DraftParser());
  });

  test('returns conversational reply with draft for parsed schedule', () async {
    final result = await interpreter.interpret(
      userText: '明天下午三点买药',
      now: now,
      timeZone: 'Asia/Shanghai',
    );

    expect(result.draft, isNotNull);
    expect(result.draft!.item.type, ItemType.calendar);
    expect(result.assistantText, contains('我理解为'));
    expect(result.assistantText, contains('买药'));
    expect(result.assistantText, contains('请确认'));
  });

  test('returns clarification as assistant reply without draft', () async {
    final result = await interpreter.interpret(
      userText: '提醒我明天交房租',
      now: now,
      timeZone: 'Asia/Shanghai',
    );

    expect(result.draft, isNull);
    expect(result.assistantText, contains('具体时间'));
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/application/local_rule_interpreter_test.dart
```

Expected: FAIL because `local_rule_interpreter.dart` does not exist.

- [ ] **Step 3: Implement LocalRuleInterpreter**

Create `hj_time/apps/claudian_planner/lib/application/local_rule_interpreter.dart`:

```dart
import '../domain/item.dart';
import 'conversation_interpreter.dart';
import 'draft_parser.dart';

class LocalRuleInterpreter implements ConversationInterpreter {
  const LocalRuleInterpreter({required this.parser});

  final DraftParser parser;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async {
    final result = parser.parse(userText, now, timeZone);
    return switch (result) {
      DraftReady() => ConversationInterpretation(
          assistantText: _readyText(result.item),
          draft: result,
        ),
      NeedsClarification() => ConversationInterpretation(
          assistantText: result.question,
        ),
    };
  }

  String _readyText(PlannerItem item) {
    final type = switch (item.type) {
      ItemType.calendar => '日程',
      ItemType.todo => '待办',
      ItemType.memo => '备忘',
    };
    final time = item.scheduledAt == null
        ? ''
        : '，时间是 ${item.scheduledAt!.toLocal()} · ${item.timeZone}';
    return '我理解为：$type「${item.title}」$time。请确认。';
  }
}
```

- [ ] **Step 4: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/application/local_rule_interpreter.dart test/application/local_rule_interpreter_test.dart && flutter test test/application/local_rule_interpreter_test.dart
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/local_rule_interpreter.dart hj_time/apps/claudian_planner/test/application/local_rule_interpreter_test.dart
git commit -m "feat: add local conversation interpreter"
```

## Task 4: Upgrade PlannerController to own conversation state

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/application/planner_controller.dart`
- Modify: `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`
- Test: `hj_time/apps/claudian_planner/test/application/planner_controller_conversation_test.dart`
- Modify existing tests when constructor signature changes:
  - `hj_time/apps/claudian_planner/test/application/planner_controller_test.dart`
  - `hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart`
  - `hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart`

**Interfaces:**
- Consumes `ConversationInterpreter`, `ConversationMessage`, `ConversationRole`.
- Changes `PlannerController` constructor to require `interpreter`.
- Produces `List<ConversationMessage> messages`.
- Produces `bool isSendingMessage`.
- Produces `Future<void> submitMessage(String message)` that appends user message immediately, then assistant message.
- Produces `confirmDraft()` success/failure assistant replies.
- Produces `cancelDraft()` assistant reply.

- [ ] **Step 1: Write failing controller conversation tests**

Create `hj_time/apps/claudian_planner/test/application/planner_controller_conversation_test.dart`:

```dart
import 'package:claudian_planner/application/conversation_interpreter.dart';
import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late MemoryRepository repository;
  late PlannerController controller;
  late DraftReady draft;

  setUp(() {
    repository = MemoryRepository();
    final now = DateTime(2026, 7, 23, 9);
    draft = DraftReady(
      PlannerItem(
        id: 'draft-1',
        type: ItemType.todo,
        title: '买菜',
        scheduledAt: null,
        duration: null,
        timeZone: null,
        priority: null,
        recurrence: null,
        status: ItemStatus.open,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
    );
    controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => now,
        nextOperationId: () => 'op-1',
      ),
      parser: DraftParser(),
      interpreter: FakeInterpreter(
        result: ConversationInterpretation(
          assistantText: '我理解为：待办「买菜」。请确认。',
          draft: draft,
        ),
      ),
      now: () => now,
      timeZone: () => 'Asia/Shanghai',
    );
  });

  test('submit message appends user and assistant messages', () async {
    await controller.submitMessage('买菜');

    expect(controller.messages, hasLength(2));
    expect(controller.messages[0].role, ConversationRole.user);
    expect(controller.messages[0].text, '买菜');
    expect(controller.messages[1].role, ConversationRole.assistant);
    expect(controller.messages[1].text, contains('请确认'));
    expect(controller.pendingDraft, same(draft));
  });

  test('confirm draft appends saved assistant reply', () async {
    await controller.submitMessage('买菜');
    await controller.confirmDraft();

    expect((await repository.load()).items.single.title, '买菜');
    expect(controller.pendingDraft, isNull);
    expect(controller.messages.last.text, '已加入你的计划。');
  });

  test('cancel draft appends cancelled assistant reply', () async {
    await controller.submitMessage('买菜');
    controller.cancelDraft();

    expect(controller.pendingDraft, isNull);
    expect(controller.messages.last.text, '已取消，没有写入计划。');
  });

  test('empty message is ignored', () async {
    await controller.submitMessage('   ');

    expect(controller.messages, isEmpty);
  });
}

class FakeInterpreter implements ConversationInterpreter {
  FakeInterpreter({required this.result});
  final ConversationInterpretation result;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async => result;
}

class MemoryRepository implements PlannerRepository {
  PlannerSnapshot value = PlannerSnapshot.empty();

  @override
  Future<void> clear() async => value = PlannerSnapshot.empty();

  @override
  Future<PlannerSnapshot> load() async => value;

  @override
  Future<void> save(PlannerSnapshot snapshot) async => value = snapshot;
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/application/planner_controller_conversation_test.dart
```

Expected: FAIL because controller has no `interpreter` constructor parameter and no `messages` list.

- [ ] **Step 3: Update PlannerController constructor and state**

Modify `hj_time/apps/claudian_planner/lib/application/planner_controller.dart` imports:

```dart
import 'conversation_interpreter.dart';
import 'conversation_message.dart';
```

Add constructor parameter and field:

```dart
    required this.interpreter,
```

```dart
  final ConversationInterpreter interpreter;
```

Add message state:

```dart
  final List<ConversationMessage> _messages = [];
  List<ConversationMessage> get messages => List.unmodifiable(_messages);
  bool _isSendingMessage = false;
  bool get isSendingMessage => _isSendingMessage;
```

Add helper methods inside the class:

```dart
  String _nextMessageId() => 'message-${now().microsecondsSinceEpoch}-${_messages.length}';

  void _appendMessage({
    required ConversationRole role,
    required String text,
    DraftReady? draft,
  }) {
    _messages.add(
      ConversationMessage(
        id: _nextMessageId(),
        role: role,
        text: text,
        createdAt: now(),
        draft: draft,
      ),
    );
  }
```

- [ ] **Step 4: Replace submitMessage behavior**

Replace existing `submitMessage` in `PlannerController` with:

```dart
  Future<void> submitMessage(String message) async {
    final text = message.trim();
    if (text.isEmpty || _isSendingMessage) return;
    _appendMessage(role: ConversationRole.user, text: text);
    _isSendingMessage = true;
    notifyListeners();
    try {
      final interpretation = await interpreter.interpret(
        userText: text,
        now: now(),
        timeZone: timeZone(),
      );
      pendingDraft = interpretation.draft;
      _appendMessage(
        role: ConversationRole.assistant,
        text: interpretation.assistantText,
        draft: interpretation.draft,
      );
    } catch (_) {
      pendingDraft = null;
      _appendMessage(
        role: ConversationRole.assistant,
        text: '我刚才没有处理成功，请换个说法再试一次。',
      );
    } finally {
      _isSendingMessage = false;
      notifyListeners();
    }
  }
```

- [ ] **Step 5: Add assistant replies to confirm and cancel**

In `confirmDraft`, after successful create and `pendingDraft = null`, append:

```dart
      _appendMessage(role: ConversationRole.assistant, text: '已加入你的计划。');
```

In the duplicate-draft branch, after `pendingDraft = null`, append:

```dart
      _appendMessage(
        role: ConversationRole.assistant,
        text: '这条计划已经存在，我没有重复创建。',
      );
```

Replace `cancelDraft()` with:

```dart
  void cancelDraft() {
    if (pendingDraft == null) return;
    pendingDraft = null;
    _appendMessage(role: ConversationRole.assistant, text: '已取消，没有写入计划。');
    notifyListeners();
  }
```

- [ ] **Step 6: Wire interpreter in planner factory**

In `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`, import:

```dart
import '../application/local_rule_interpreter.dart';
```

When constructing `PlannerController`, pass:

```dart
interpreter: LocalRuleInterpreter(parser: DraftParser()),
```

Keep the existing `parser: DraftParser()` parameter for compatibility in this task. A later refactor may remove direct parser use.

- [ ] **Step 7: Update existing test constructors**

In existing tests that instantiate `PlannerController`, add this import when missing:

```dart
import 'package:claudian_planner/application/local_rule_interpreter.dart';
```

Then add this argument:

```dart
interpreter: LocalRuleInterpreter(parser: DraftParser()),
```

Apply to:

- `hj_time/apps/claudian_planner/test/application/planner_controller_test.dart`
- `hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart`
- `hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart`

- [ ] **Step 8: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/application/planner_controller.dart lib/data/planner_factory.dart test/application/planner_controller_conversation_test.dart test/application/planner_controller_test.dart test/presentation/chat_page_test.dart test/presentation/board_external_event_test.dart && flutter test test/application/planner_controller_conversation_test.dart test/application/planner_controller_test.dart
```

Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/planner_controller.dart hj_time/apps/claudian_planner/lib/data/planner_factory.dart hj_time/apps/claudian_planner/test/application/planner_controller_conversation_test.dart hj_time/apps/claudian_planner/test/application/planner_controller_test.dart hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart
git commit -m "feat: add planner conversation state"
```

## Task 5: Render chat bubbles and embedded confirmation card

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`
- Test: `hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart`

**Interfaces:**
- Consumes `PlannerController.messages`, `ConversationMessage`, `ConversationRole`, and `ConversationMessage.draft`.
- Produces right-aligned user bubbles and left-aligned assistant bubbles.
- Produces embedded confirmation card directly under assistant message with draft.
- Keeps Enter and Send button behavior.

- [ ] **Step 1: Write failing chat UI test**

Create `hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart`:

```dart
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/chat_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows user bubble assistant bubble and embedded confirmation', (
    tester,
  ) async {
    final repository = MemoryRepository();
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23, 9),
        nextOperationId: () => 'op-1',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => DateTime(2026, 7, 23, 9),
      timeZone: () => 'Asia/Shanghai',
    );

    await tester.pumpWidget(MaterialApp(home: ChatPage(controller: controller)));
    await tester.enterText(find.byType(TextField), '买菜');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();

    expect(find.text('买菜'), findsWidgets);
    expect(find.textContaining('我理解为'), findsOneWidget);
    expect(find.text('请确认'), findsNothing);
    expect(find.widgetWithText(FilledButton, '确认'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '取消'), findsOneWidget);
  });

  testWidgets('confirmation success appears as assistant message', (tester) async {
    final repository = MemoryRepository();
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23, 9),
        nextOperationId: () => 'op-1',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => DateTime(2026, 7, 23, 9),
      timeZone: () => 'Asia/Shanghai',
    );

    await tester.pumpWidget(MaterialApp(home: ChatPage(controller: controller)));
    await tester.enterText(find.byType(TextField), '买菜');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, '确认'));
    await tester.pumpAndSettle();

    expect(find.text('已加入你的计划。'), findsOneWidget);
    expect((await repository.load()).items, hasLength(1));
  });
}

class MemoryRepository implements PlannerRepository {
  PlannerSnapshot value = PlannerSnapshot.empty();

  @override
  Future<void> clear() async => value = PlannerSnapshot.empty();

  @override
  Future<PlannerSnapshot> load() async => value;

  @override
  Future<void> save(PlannerSnapshot snapshot) async => value = snapshot;
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/presentation/chat_page_conversation_test.dart
```

Expected: FAIL because current ChatPage does not render message bubbles from `controller.messages`.

- [ ] **Step 3: Replace Expanded content with message list**

In `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`, replace the current `Expanded(child: draft is DraftReady ? ... )` block with:

```dart
              Expanded(
                child: widget.controller.messages.isEmpty
                    ? const Align(
                        alignment: Alignment.topLeft,
                        child: Text('告诉我你的日程、待办或备忘。'),
                      )
                    : ListView.builder(
                        itemCount: widget.controller.messages.length,
                        itemBuilder: (context, index) {
                          final message = widget.controller.messages[index];
                          return _MessageBubble(
                            message: message,
                            isConfirming: widget.controller.isConfirmingDraft,
                            onConfirm: widget.controller.confirmDraft,
                            onCancel: widget.controller.cancelDraft,
                          );
                        },
                      ),
              ),
```

- [ ] **Step 4: Add MessageBubble widget**

In `chat_page.dart`, add imports:

```dart
import '../application/conversation_message.dart';
```

Add widget above `_ConfirmationCard`:

```dart
class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.isConfirming,
    required this.onConfirm,
    required this.onCancel,
  });

  final ConversationMessage message;
  final bool isConfirming;
  final Future<void> Function() onConfirm;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    final bubbleColor = isUser
        ? Theme.of(context).colorScheme.primaryContainer
        : Theme.of(context).colorScheme.surfaceContainerHighest;
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        child: Card(
          color: bubbleColor,
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment:
                  isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
              children: [
                Text(message.text),
                if (message.draft != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: _ConfirmationCard(
                      draft: message.draft!,
                      isConfirming: isConfirming,
                      onConfirm: onConfirm,
                      onCancel: onCancel,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
```

- [ ] **Step 5: Keep input behavior and send loading**

Change send button in `ChatPage` from:

```dart
FilledButton(onPressed: _send, child: const Text('发送')),
```

to:

```dart
FilledButton(
  onPressed: widget.controller.isSendingMessage ? null : _send,
  child: Text(widget.controller.isSendingMessage ? '理解中...' : '发送'),
),
```

Change `_send()` to avoid empty sends:

```dart
  Future<void> _send() async {
    final text = _message.text.trim();
    if (text.isEmpty) return;
    _message.clear();
    await widget.controller.submitMessage(text);
  }
```

- [ ] **Step 6: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/presentation/chat_page.dart test/presentation/chat_page_conversation_test.dart && flutter test test/presentation/chat_page_conversation_test.dart test/presentation/chat_page_test.dart
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/presentation/chat_page.dart hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart
git commit -m "feat: render planner conversation bubbles"
```

## Task 6: Refresh README and run final verification

**Files:**
- Modify: `hj_time/apps/claudian_planner/README.md`
- Modify: `hj_time/docs/2026-07-23-claudian-conversation-v1-design.md`

**Interfaces:**
- Consumes all previous tasks.
- Produces updated docs saying conversation v1 is local-rule based and not model-connected.

- [ ] **Step 1: Update README conversation section**

In `hj_time/apps/claudian_planner/README.md`, add this bullet under 功能概览 if not already present:

```markdown
- **聊天式反馈**：发送后会显示用户消息、Agent 回复、确认卡、保存成功或失败提示；当前版本仍是本地规则解析，尚未接入大模型。
```

- [ ] **Step 2: Add implementation note to design spec**

Append to `hj_time/docs/2026-07-23-claudian-conversation-v1-design.md`:

```markdown
## 11. Implementation Note

Conversation v1 is implemented with `LocalRuleInterpreter`; it provides visible chat feedback and broader deterministic Chinese parsing, but it does not call a remote model. Future model support should implement the same `ConversationInterpreter` interface and preserve confirmation-before-write behavior.
```

- [ ] **Step 3: Run full tests**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test
```

Expected: all tests PASS.

- [ ] **Step 4: Run static analysis**

Run:

```bash
cd hj_time/apps/claudian_planner && dart analyze
```

Expected: `No issues found!`

- [ ] **Step 5: Build Linux debug bundle**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter build linux --debug --no-pub && test -x build/linux/x64/debug/bundle/claudian_planner
```

Expected: Flutter reports the Linux app was built and the executable exists.

- [ ] **Step 6: Commit docs**

```bash
git add hj_time/apps/claudian_planner/README.md hj_time/docs/2026-07-23-claudian-conversation-v1-design.md
git commit -m "docs: update conversation v1 notes"
```

- [ ] **Step 7: Confirm branch status**

Run:

```bash
git status --short
git log --oneline -8
```

Expected: no uncommitted application or docs changes except unrelated Obsidian plugin state if it existed before execution.
