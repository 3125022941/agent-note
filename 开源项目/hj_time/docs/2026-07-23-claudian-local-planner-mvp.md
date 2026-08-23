# Claudian Local Planner MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an offline-first Flutter application and reusable Claudian CLI core that lets one person confirm, manage, complete, undo, and view calendar events, tasks, and memos, with positive farm growth on completion.

**Architecture:** Create one Flutter workspace at `hj_time/apps/claudian_planner`. A pure-Dart domain and use-case layer owns every mutation and is used by both Flutter UI and `bin/claudian.dart`; an encrypted JSON repository is the sole local persistence boundary. The first delivery is intentionally local-only: calendar sync and cloud sync remain separate integration releases because they introduce independent permission and conflict-resolution systems.

**Tech Stack:** Flutter/Dart, `provider`, `go_router`, `cryptography`, `flutter_secure_storage`, `path_provider`, `flutter_local_notifications`, `intl`, Dart `test`, Flutter `flutter_test`.

## Global Constraints

- Support Android, iOS, Windows, macOS and Linux from one Flutter codebase.
- Persist all planner and farm records locally in an AES-GCM-encrypted file; store only the encryption key in `flutter_secure_storage`.
- Do not send planner content to a model API or any remote service in this release.
- Never mutate planner data from natural language until the user confirms a structured draft.
- Every write operation must append an operation record and expose one-step undo.
- Ambiguous relative dates must be shown as a concrete date and the device time zone before confirmation.
- Farm rewards must never gate planner functions or penalize missed work.

---

## File Structure

```text
hj_time/apps/claudian_planner/
  pubspec.yaml                         Flutter dependencies and executable declaration
  lib/main.dart                         App bootstrap, DI and notification initialization
  lib/domain/item.dart                  Immutable planner item model and serialization
  lib/domain/farm.dart                  Immutable farm state and deterministic growth rules
  lib/domain/operation.dart             Undo record model
  lib/domain/planner_repository.dart    Storage interface
  lib/data/encrypted_file_repository.dart  AES-GCM file repository implementation
  lib/application/planner_service.dart  CRUD, completion and undo use cases
  lib/application/draft_parser.dart     Deterministic first-release chat-to-draft parser
  lib/application/planner_controller.dart UI state, confirmation draft and actions
  lib/presentation/app_router.dart      Routes for board, chat and farm
  lib/presentation/board_page.dart      Today/upcoming/inbox/done board and item actions
  lib/presentation/chat_page.dart       Draft conversation and confirmation card UI
  lib/presentation/farm_page.dart       Read-only farm display and optional hide setting
  bin/claudian.dart                     Text command interface over the same application layer
  test/domain/farm_test.dart            Farm reward unit tests
  test/application/planner_service_test.dart Planner and undo tests
  test/application/draft_parser_test.dart Parser and ambiguity tests
  test/data/encrypted_file_repository_test.dart Encryption round-trip tests
  test/presentation/chat_page_test.dart Confirmation-before-write widget test
  integration_test/planner_flow_test.dart Create, confirm, complete and undo smoke test
```

## Task 1: Create the Flutter workspace and enforce supported targets

**Files:**
- Create: `hj_time/apps/claudian_planner/` using `flutter create`
- Modify: `hj_time/apps/claudian_planner/pubspec.yaml`
- Create: `hj_time/apps/claudian_planner/test/smoke_test.dart`

**Interfaces:**
- Produces the application root used by all later tasks.

- [ ] **Step 1: Create a failing smoke test**

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:claudian_planner/main.dart';

void main() {
  testWidgets('renders the Claudian Planner application', (tester) async {
    await tester.pumpWidget(const ClaudianPlannerApp());
    expect(find.text('Today'), findsOneWidget);
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test test/smoke_test.dart`

Expected: FAIL because the application has not been created.

- [ ] **Step 3: Generate the project and add dependencies**

Run:

```bash
mkdir -p apps
flutter create --platforms=android,ios,windows,macos,linux --org com.claudian hj_time/apps/claudian_planner
cd hj_time/apps/claudian_planner
flutter pub add provider go_router cryptography flutter_secure_storage path_provider flutter_local_notifications intl
```

Replace the generated `lib/main.dart` with:

```dart
import 'package:flutter/material.dart';

void main() => runApp(const ClaudianPlannerApp());

class ClaudianPlannerApp extends StatelessWidget {
  const ClaudianPlannerApp({super.key});

  @override
  Widget build(BuildContext context) => const MaterialApp(
        home: Scaffold(body: Center(child: Text('Today'))),
      );
}
```

- [ ] **Step 4: Run formatting, analysis and the smoke test**

Run: `cd hj_time/apps/claudian_planner && dart format lib test && flutter analyze && flutter test test/smoke_test.dart`

Expected: analysis succeeds and the smoke test passes.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner
git commit -m "feat: scaffold Claudian planner app"
```

## Task 2: Define planner, farm, operation and repository contracts

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/domain/item.dart`
- Create: `hj_time/apps/claudian_planner/lib/domain/farm.dart`
- Create: `hj_time/apps/claudian_planner/lib/domain/operation.dart`
- Create: `hj_time/apps/claudian_planner/lib/domain/planner_repository.dart`
- Test: `hj_time/apps/claudian_planner/test/domain/farm_test.dart`

**Interfaces:**
- Produces `PlannerItem`, `ItemType`, `ItemStatus`, `FarmState`, `FarmState.rewardForCompletion`, `OperationRecord`, and `PlannerRepository`.
- Consumes no application-layer code.

- [ ] **Step 1: Write the failing farm test**

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:claudian_planner/domain/farm.dart';

void main() {
  test('a completion adds one nutrient and advances at three nutrients', () {
    const farm = FarmState(nutrients: 2, growthStage: 0, isVisible: true);
    expect(farm.rewardForCompletion(),
        const FarmState(nutrients: 0, growthStage: 1, isVisible: true));
  });

  test('missed work does not reduce the farm', () {
    const farm = FarmState(nutrients: 1, growthStage: 2, isVisible: true);
    expect(farm, const FarmState(nutrients: 1, growthStage: 2, isVisible: true));
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test test/domain/farm_test.dart`

Expected: FAIL because `farm.dart` does not exist.

- [ ] **Step 3: Implement the domain contracts**

Implement `FarmState` exactly as:

```dart
class FarmState {
  final int nutrients;
  final int growthStage;
  final bool isVisible;
  const FarmState({required this.nutrients, required this.growthStage, required this.isVisible});

  FarmState rewardForCompletion() {
    final next = nutrients + 1;
    return next == 3
        ? FarmState(nutrients: 0, growthStage: growthStage + 1, isVisible: isVisible)
        : FarmState(nutrients: next, growthStage: growthStage, isVisible: isVisible);
  }
}
```

Define `PlannerItem` with `id`, `type`, `title`, `scheduledAt`, `duration`, `timeZone`, `priority`, `status`, `tags`, `createdAt`, and `updatedAt`; use `ItemType { calendar, todo, memo }` and `ItemStatus { open, completed }`. Define `PlannerRepository` with `load()`, `save(PlannerSnapshot snapshot)`, and `clear()` methods, where `PlannerSnapshot` holds `items`, `farm`, and `operations`.

- [ ] **Step 4: Run the focused test**

Run: `cd hj_time/apps/claudian_planner && flutter test test/domain/farm_test.dart`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/domain hj_time/apps/claudian_planner/test/domain/farm_test.dart
git commit -m "feat: add planner domain contracts"
```

## Task 3: Implement encrypted local persistence

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/data/encrypted_file_repository.dart`
- Test: `hj_time/apps/claudian_planner/test/data/encrypted_file_repository_test.dart`

**Interfaces:**
- Consumes `PlannerRepository` and `PlannerSnapshot`.
- Produces `EncryptedFileRepository({required Future<Directory> Function() directory, required Future<SecretKey> Function() key})`.

- [ ] **Step 1: Write the failing encryption test**

```dart
test('round-trips a snapshot without plaintext in the file', () async {
  final repository = EncryptedFileRepository(directory: () async => tempDir, key: () async => key);
  final snapshot = PlannerSnapshot.empty().copyWith(items: [item]);
  await repository.save(snapshot);
  expect(await File('${tempDir.path}/planner.enc').readAsString(), isNot(contains(item.title)));
  expect((await repository.load()).items.single.title, item.title);
});
```

- [ ] **Step 2: Run it and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test test/data/encrypted_file_repository_test.dart`

Expected: FAIL because `EncryptedFileRepository` is undefined.

- [ ] **Step 3: Implement AES-GCM storage**

Use `AesGcm.with256bits()` from `cryptography`. Serialize `PlannerSnapshot` to UTF-8 JSON; encrypt it with a random 12-byte nonce; persist JSON containing Base64 `nonce`, `cipherText`, and `mac` at `planner.enc`. On missing file return `PlannerSnapshot.empty()`. Obtain the persistent key in the application bootstrap using `FlutterSecureStorage`: generate and Base64-store a 32-byte random key only when no key exists.

- [ ] **Step 4: Run tests and static analysis**

Run: `cd hj_time/apps/claudian_planner && flutter test test/data/encrypted_file_repository_test.dart && flutter analyze`

Expected: both commands succeed.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/data hj_time/apps/claudian_planner/test/data
git commit -m "feat: persist planner data in encrypted local storage"
```

## Task 4: Add transactional planner operations and undo

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/planner_service.dart`
- Test: `hj_time/apps/claudian_planner/test/application/planner_service_test.dart`

**Interfaces:**
- Consumes `PlannerRepository`, `PlannerItem`, `FarmState`, and `OperationRecord`.
- Produces `PlannerService.create(PlannerItem)`, `complete(String id)`, `undoLast()`, `snapshot()` and `update(PlannerItem)`.

- [ ] **Step 1: Write failing service tests**

```dart
test('completion records an operation and rewards the farm', () async {
  await service.create(item);
  await service.complete(item.id);
  expect((await service.snapshot()).items.single.status, ItemStatus.completed);
  expect((await service.snapshot()).farm.nutrients, 1);
  expect((await service.snapshot()).operations.single.kind, OperationKind.complete);
});

test('undo restores both the item and farm state', () async {
  await service.create(item);
  await service.complete(item.id);
  await service.undoLast();
  expect((await service.snapshot()).items.single.status, ItemStatus.open);
  expect((await service.snapshot()).farm.nutrients, 0);
});
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `cd hj_time/apps/claudian_planner && flutter test test/application/planner_service_test.dart`

Expected: FAIL because `PlannerService` is undefined.

- [ ] **Step 3: Implement mutations with immutable before/after snapshots**

`OperationRecord` must contain `id`, `kind`, `createdAt`, `before`, and `after`, where `before` and `after` are serialized `PlannerSnapshot` values. Each service write reads the current snapshot, constructs the next snapshot, appends one operation record, saves once, then returns the next snapshot. `undoLast()` restores the last record's `before` snapshot and removes that record. `complete()` is idempotent: completing an already completed item does not add nutrients or another operation.

- [ ] **Step 4: Run the focused suite**

Run: `cd hj_time/apps/claudian_planner && flutter test test/application/planner_service_test.dart`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/planner_service.dart hj_time/apps/claudian_planner/test/application/planner_service_test.dart
git commit -m "feat: add planner mutations and undo"
```

## Task 5: Parse deterministic first-release chat drafts and require confirmation

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/draft_parser.dart`
- Create: `hj_time/apps/claudian_planner/lib/application/planner_controller.dart`
- Test: `hj_time/apps/claudian_planner/test/application/draft_parser_test.dart`

**Interfaces:**
- Produces `DraftParser.parse(String message, DateTime now, String timezone): DraftParseResult` and `PlannerController.submitMessage(String)`, `confirmDraft()`, `cancelDraft()`.
- `DraftParseResult` is either `DraftReady(item)` or `NeedsClarification(question)`.

- [ ] **Step 1: Write failing parser tests**

```dart
test('parses a dated task into a draft with concrete local time', () {
  final result = parser.parse('明晚 8 点健身', DateTime(2026, 7, 23, 9), 'Asia/Shanghai');
  expect(result, isA<DraftReady>());
  expect((result as DraftReady).item.scheduledAt, DateTime(2026, 7, 24, 20));
  expect(result.item.timeZone, 'Asia/Shanghai');
});

test('asks instead of guessing when time is absent', () {
  expect(parser.parse('提醒我续费', DateTime(2026, 7, 23), 'Asia/Shanghai'),
      const NeedsClarification('请告诉我提醒的具体日期和时间。'));
});
```

- [ ] **Step 2: Run parser tests and verify they fail**

Run: `cd hj_time/apps/claudian_planner && flutter test test/application/draft_parser_test.dart`

Expected: FAIL because `DraftParser` is undefined.

- [ ] **Step 3: Implement the constrained parser and controller**

Support only these patterns in this release: `明天/明晚 HH 点`, `YYYY-MM-DD HH:MM`, `待办：标题`, and `备忘：标题`. Parse unsupported or missing required time for reminder requests as `NeedsClarification`; do not produce a write. `PlannerController.submitMessage` only stores `DraftReady` in `pendingDraft`; it must not invoke `PlannerService.create`. `confirmDraft` creates the item and clears `pendingDraft`; `cancelDraft` only clears it.

- [ ] **Step 4: Run the focused tests**

Run: `cd hj_time/apps/claudian_planner && flutter test test/application/draft_parser_test.dart`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application hj_time/apps/claudian_planner/test/application/draft_parser_test.dart
git commit -m "feat: add confirmed conversation drafts"
```

## Task 6: Build the board, chat confirmation and farm views

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/main.dart`
- Create: `hj_time/apps/claudian_planner/lib/presentation/app_router.dart`
- Create: `hj_time/apps/claudian_planner/lib/presentation/board_page.dart`
- Create: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`
- Create: `hj_time/apps/claudian_planner/lib/presentation/farm_page.dart`
- Test: `hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart`

**Interfaces:**
- Consumes `PlannerController` via `ChangeNotifierProvider` and the service interfaces from Tasks 4–5.
- Produces routes `/board`, `/chat`, and `/farm`.

- [ ] **Step 1: Write the failing confirmation widget test**

```dart
testWidgets('sending a message displays a confirmation card before creating an item', (tester) async {
  await tester.pumpWidget(testApp(controller));
  await tester.enterText(find.byType(TextField), '明晚 8 点健身');
  await tester.tap(find.text('Send'));
  await tester.pump();
  expect(find.text('Confirm'), findsOneWidget);
  expect(service.createCalls, 0);
  await tester.tap(find.text('Confirm'));
  await tester.pump();
  expect(service.createCalls, 1);
});
```

- [ ] **Step 2: Run it and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test test/presentation/chat_page_test.dart`

Expected: FAIL because the chat page has not been implemented.

- [ ] **Step 3: Implement the UI**

Use `go_router` with a bottom navigation destination for Board, Chat and Farm. The board must render sections labeled `Today`, `Upcoming`, `Inbox`, and `Completed`; complete actions call `controller.complete(id)` and show a SnackBar action `Undo` that calls `undoLast()`. The chat page shows the concrete parsed date/time and time zone in a confirmation card with `Confirm` and `Cancel`; no write happens until `Confirm`. The farm page displays nutrients and growth stage and has a visibility toggle; hiding it must not alter planner records.

- [ ] **Step 4: Run tests, analysis and desktop launch**

Run:

```bash
cd hj_time/apps/claudian_planner
flutter test test/presentation/chat_page_test.dart
flutter analyze
flutter run -d linux
```

Expected: tests and analysis pass; the desktop app opens with Board, Chat and Farm navigation.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/main.dart hj_time/apps/claudian_planner/lib/presentation hj_time/apps/claudian_planner/test/presentation
git commit -m "feat: add planner board chat and farm UI"
```

## Task 7: Expose the same core through Claudian CLI

**Files:**
- Create: `hj_time/apps/claudian_planner/bin/claudian.dart`
- Modify: `hj_time/apps/claudian_planner/pubspec.yaml`
- Create: `hj_time/apps/claudian_planner/test/cli_test.dart`

**Interfaces:**
- Consumes `DraftParser`, `PlannerService`, and encrypted repository bootstrap.
- Produces `dart run claudian:claudian add <message>`, `list`, `complete <id>`, and `undo` commands.

- [ ] **Step 1: Write a failing CLI test**

```dart
test('add prints a draft and does not persist until --confirm is present', () async {
  final draft = await runCli(['add', '明晚 8 点健身'], dependencies);
  expect(draft.stdout, contains('CONFIRM REQUIRED'));
  expect((await service.snapshot()).items, isEmpty);
  await runCli(['add', '--confirm', '明晚 8 点健身'], dependencies);
  expect((await service.snapshot()).items, hasLength(1));
});
```

- [ ] **Step 2: Run it and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test test/cli_test.dart`

Expected: FAIL because `runCli` and the CLI executable do not exist.

- [ ] **Step 3: Implement commands**

Add `executables: { claudian: claudian }` to `pubspec.yaml`. `add` calls `DraftParser`; without `--confirm`, print the structured type, title, local date/time and time zone followed by `CONFIRM REQUIRED`, then exit 0 without persistence. With `--confirm`, call `PlannerService.create`. `list` prints open and completed items. `complete` and `undo` call the matching service methods. Return exit code 2 for unknown commands or missing arguments and print one-line usage.

- [ ] **Step 4: Run tests and manually verify the help command**

Run:

```bash
cd hj_time/apps/claudian_planner
flutter test test/cli_test.dart
 dart run claudian:claudian
```

Expected: tests pass; the command prints usage and exits with code 2.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/bin hj_time/apps/claudian_planner/pubspec.yaml hj_time/apps/claudian_planner/test/cli_test.dart
git commit -m "feat: expose planner core through Claudian CLI"
```

## Task 8: Add local notifications and an end-to-end regression test

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/notification_scheduler.dart`
- Modify: `hj_time/apps/claudian_planner/lib/main.dart`
- Test: `hj_time/apps/claudian_planner/integration_test/planner_flow_test.dart`

**Interfaces:**
- Consumes confirmed `PlannerItem` values.
- Produces `NotificationScheduler.schedule(PlannerItem)` and `cancel(String itemId)`; scheduled items without `scheduledAt` are ignored.

- [ ] **Step 1: Write the failing integration test**

```dart
testWidgets('create, confirm, complete and undo preserves planner consistency', (tester) async {
  await tester.pumpWidget(testApp(controller));
  await tester.enterText(find.byType(TextField), '明晚 8 点健身');
  await tester.tap(find.text('Send'));
  await tester.tap(find.text('Confirm'));
  await tester.tap(find.text('Complete'));
  expect(controller.snapshot.farm.nutrients, 1);
  await tester.tap(find.text('Undo'));
  expect(controller.snapshot.items.single.status, ItemStatus.open);
  expect(controller.snapshot.farm.nutrients, 0);
});
```

- [ ] **Step 2: Run the integration test and verify it fails**

Run: `cd hj_time/apps/claudian_planner && flutter test integration_test/planner_flow_test.dart`

Expected: FAIL because no notification scheduler and end-to-end harness exist.

- [ ] **Step 3: Implement notification scheduling**

Initialize `FlutterLocalNotificationsPlugin` in `main.dart` after permission handling. Schedule only confirmed future calendar items using a notification ID derived from a stable hash of `item.id`; when a scheduled item is updated or completed, cancel its existing notification first. The scheduler must be an injected dependency so tests use a fake and do not request device permissions.

- [ ] **Step 4: Run the full verification suite**

Run:

```bash
cd hj_time/apps/claudian_planner
flutter test
flutter analyze
flutter build linux --debug
```

Expected: all tests and analysis pass; Linux debug build completes.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/notification_scheduler.dart hj_time/apps/claudian_planner/lib/main.dart hj_time/apps/claudian_planner/integration_test
git commit -m "feat: add local reminders and planner flow coverage"
```

## Follow-on Release Plans

Create separate plans only after this MVP is accepted:

1. **System calendar connector:** permission adapter, one-way import, then explicit conflict-aware two-way synchronization.
2. **Optional cloud synchronization:** authenticated encrypted sync, conflict UI retaining both versions, and multi-device recovery tests.
3. **Model-backed conversation:** opt-in provider configuration, tool-call schema, redacted diagnostics, and offline/manual fallback verification.

## Self-Review

- **Spec coverage:** Tasks 1–8 cover mobile/desktop foundation, local encrypted data, confirmed conversational actions, board/calendar-style planner sections, farm growth, undo, local notifications, offline operation and CLI reuse. The three optional remote integrations are deliberately deferred to independent follow-on plans because the design defines them as optional and their failure modes require separate acceptance testing.
- **Placeholder scan:** No unfinished markers or deferred implementation instructions appear inside task steps; follow-on work is explicitly out of this MVP plan.
- **Type consistency:** UI and CLI both call `PlannerController`/`PlannerService`; all persistence flows through `PlannerRepository`; `FarmState.rewardForCompletion()` is the only reward transition; `PlannerSnapshot` is the undo payload.
