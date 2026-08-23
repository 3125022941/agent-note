# Claudian Calendar Readonly Import Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a safe read-only external calendar import path so Claudian Planner can show imported calendar events in the existing board without allowing local edit, delete, complete, or farm rewards on those imported events.

**Architecture:** Keep the existing local-first architecture. Add a pure-Dart calendar import boundary (`CalendarConnector`, `CalendarEvent`, `CalendarImportService`) that writes through the existing encrypted `PlannerRepository`; add one verifiable local `.ics` connector for CLI and tests, while the Flutter app gets an unavailable connector until platform-native permissions are implemented. Imported events become normal `PlannerItem` records with explicit external-source metadata and write-protection flags.

**Tech Stack:** Flutter/Dart, existing `provider`, existing encrypted JSON repository, Dart/Flutter tests, no model API, no remote calendar OAuth in this release.

## Global Constraints

- Work in an isolated branch/worktree during execution; do not implement directly on a dirty main workspace.
- Store all project documentation under `hj_time/docs/`.
- Persist imported records in the existing AES-GCM encrypted repository; do not create a second calendar database.
- Do not send calendar content to any model API or remote service.
- Treat all imported external events as read-only.
- Do not modify, delete, complete, or reward farm progress for imported external events.
- Keep local planner creation, completion, undo, notifications, and farm behavior unchanged for non-imported items.
- First implementation is one-way import only; no bidirectional sync and no OAuth.
- Use TDD: every task starts with a failing focused test, then minimal implementation, then verification, then commit.

---

## File Structure

```text
hj_time/apps/claudian_planner/lib/domain/item.dart
  Add external-source metadata fields to PlannerItem serialization and copyWith.

hj_time/apps/claudian_planner/lib/domain/operation.dart
  Add `OperationKind.importCalendar` so calendar imports remain auditable and undoable.

hj_time/apps/claudian_planner/lib/calendar/calendar_event.dart
  Pure data model returned by calendar connectors.

hj_time/apps/claudian_planner/lib/calendar/calendar_connector.dart
  CalendarConnector interface plus CalendarConnectorException.

hj_time/apps/claudian_planner/lib/calendar/calendar_import_service.dart
  Import orchestration: map external events to PlannerItem, upsert, mark external removals, return ImportSummary.

hj_time/apps/claudian_planner/lib/data/ics_calendar_connector.dart
  Verifiable local connector that reads a local .ics file and emits concrete CalendarEvent instances.

hj_time/apps/claudian_planner/lib/data/unavailable_calendar_connector.dart
  Safe default app connector that reports calendar import is unavailable on the current platform/configuration.

hj_time/apps/claudian_planner/lib/application/planner_service.dart
  Enforce read-only write protection for update and complete.

hj_time/apps/claudian_planner/lib/application/planner_controller.dart
  Add calendar import action and last import message for UI.

hj_time/apps/claudian_planner/lib/application/cli_runner.dart
  Add `claudian calendar import --ics <path>` command.

hj_time/apps/claudian_planner/lib/data/planner_factory.dart
  Wire the default unavailable connector into PlannerController.

hj_time/apps/claudian_planner/lib/presentation/board_page.dart
  Display external/read-only badges and hide complete button for imported events.

hj_time/apps/claudian_planner/lib/presentation/chat_page.dart
  Add a small import button/message area.

hj_time/apps/claudian_planner/test/domain/item_external_fields_test.dart
hj_time/apps/claudian_planner/test/calendar/calendar_import_service_test.dart
hj_time/apps/claudian_planner/test/data/ics_calendar_connector_test.dart
hj_time/apps/claudian_planner/test/application/planner_service_readonly_test.dart
hj_time/apps/claudian_planner/test/cli_calendar_import_test.dart
hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart
  Focused regression coverage for this feature.
```

## Task 1: Add external-source metadata to PlannerItem

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/domain/item.dart`
- Test: `hj_time/apps/claudian_planner/test/domain/item_external_fields_test.dart`

**Interfaces:**
- Consumes: existing `PlannerItem`, `ItemType`, `ItemStatus`.
- Produces: `PlannerItem.externalSourceId`, `externalEventId`, `isReadOnly`, `lastImportedAt`, `externalRemovedAt`; `PlannerItem.externalKey` getter returning `String?`.

- [ ] **Step 1: Write the failing serialization test**

Create `hj_time/apps/claudian_planner/test/domain/item_external_fields_test.dart`:

```dart
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('serializes external calendar metadata and external key', () {
    final importedAt = DateTime.utc(2026, 7, 23, 8);
    final removedAt = DateTime.utc(2026, 7, 24, 8);
    final item = PlannerItem(
      id: 'system-calendar-event-1',
      type: ItemType.calendar,
      title: '外部会议',
      scheduledAt: DateTime.utc(2026, 7, 25, 10),
      duration: const Duration(minutes: 30),
      timeZone: 'Asia/Shanghai',
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const ['external-calendar'],
      createdAt: importedAt,
      updatedAt: importedAt,
      sourceConversationId: null,
      externalSourceId: 'system-calendar',
      externalEventId: 'event-1',
      isReadOnly: true,
      lastImportedAt: importedAt,
      externalRemovedAt: removedAt,
    );

    final restored = PlannerItem.fromJson(item.toJson());

    expect(restored.externalSourceId, 'system-calendar');
    expect(restored.externalEventId, 'event-1');
    expect(restored.externalKey, 'system-calendar:event-1');
    expect(restored.isReadOnly, isTrue);
    expect(restored.lastImportedAt, importedAt);
    expect(restored.externalRemovedAt, removedAt);
  });

  test('old snapshots default to local writable items', () {
    final restored = PlannerItem.fromJson({
      'id': 'local-1',
      'type': 'todo',
      'title': '本地待办',
      'scheduledAt': null,
      'durationMinutes': null,
      'timeZone': null,
      'priority': null,
      'recurrence': null,
      'status': 'open',
      'tags': <String>[],
      'createdAt': '2026-07-23T00:00:00.000Z',
      'updatedAt': '2026-07-23T00:00:00.000Z',
      'sourceConversationId': null,
    });

    expect(restored.isReadOnly, isFalse);
    expect(restored.externalKey, isNull);
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd hj_time/apps/claudian_planner && flutter test test/domain/item_external_fields_test.dart
```

Expected: FAIL because the new constructor parameters and getter do not exist.

- [ ] **Step 3: Extend PlannerItem**

In `hj_time/apps/claudian_planner/lib/domain/item.dart`, add these fields to the class:

```dart
  final String? externalSourceId;
  final String? externalEventId;
  final bool isReadOnly;
  final DateTime? lastImportedAt;
  final DateTime? externalRemovedAt;
```

Add them to the constructor with default `isReadOnly = false`:

```dart
    this.externalSourceId,
    this.externalEventId,
    this.isReadOnly = false,
    this.lastImportedAt,
    this.externalRemovedAt,
```

Add this getter:

```dart
  String? get externalKey =>
      externalSourceId == null || externalEventId == null
          ? null
          : '$externalSourceId:$externalEventId';
```

Extend `copyWith` with nullable setters and clear flags:

```dart
    String? externalSourceId,
    bool clearExternalSourceId = false,
    String? externalEventId,
    bool clearExternalEventId = false,
    bool? isReadOnly,
    DateTime? lastImportedAt,
    bool clearLastImportedAt = false,
    DateTime? externalRemovedAt,
    bool clearExternalRemovedAt = false,
```

Then pass these values when constructing the copy:

```dart
    externalSourceId: clearExternalSourceId
        ? null
        : externalSourceId ?? this.externalSourceId,
    externalEventId:
        clearExternalEventId ? null : externalEventId ?? this.externalEventId,
    isReadOnly: isReadOnly ?? this.isReadOnly,
    lastImportedAt:
        clearLastImportedAt ? null : lastImportedAt ?? this.lastImportedAt,
    externalRemovedAt: clearExternalRemovedAt
        ? null
        : externalRemovedAt ?? this.externalRemovedAt,
```

Extend `toJson()`:

```dart
    'externalSourceId': externalSourceId,
    'externalEventId': externalEventId,
    'isReadOnly': isReadOnly,
    'lastImportedAt': lastImportedAt?.toIso8601String(),
    'externalRemovedAt': externalRemovedAt?.toIso8601String(),
```

Extend `fromJson()`:

```dart
    externalSourceId: json['externalSourceId'] as String?,
    externalEventId: json['externalEventId'] as String?,
    isReadOnly: json['isReadOnly'] as bool? ?? false,
    lastImportedAt: _date(json['lastImportedAt']),
    externalRemovedAt: _date(json['externalRemovedAt']),
```

- [ ] **Step 4: Run focused verification**

Run:

```bash
cd hj_time/apps/claudian_planner && dart format lib/domain/item.dart test/domain/item_external_fields_test.dart && flutter test test/domain/item_external_fields_test.dart
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/domain/item.dart hj_time/apps/claudian_planner/test/domain/item_external_fields_test.dart
git commit -m "feat: add planner item external metadata"
```

## Task 2: Enforce read-only protection in PlannerService

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/application/planner_service.dart`
- Test: `hj_time/apps/claudian_planner/test/application/planner_service_readonly_test.dart`

**Interfaces:**
- Consumes: `PlannerItem.isReadOnly` from Task 1.
- Produces: `StateError` with messages containing `read-only external item` from `PlannerService.update()` and `PlannerService.complete()` when the persisted item is read-only.

- [ ] **Step 1: Write failing read-only tests**

Create `hj_time/apps/claudian_planner/test/application/planner_service_readonly_test.dart`:

```dart
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/farm.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/operation.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late MemoryRepository repository;
  late PlannerService service;
  late PlannerItem externalItem;

  setUp(() async {
    repository = MemoryRepository();
    service = PlannerService(
      repository: repository,
      now: () => DateTime.utc(2026, 7, 23, 9),
      nextOperationId: () => 'operation-readonly',
    );
    externalItem = PlannerItem(
      id: 'imported-1',
      type: ItemType.calendar,
      title: '外部会议',
      scheduledAt: DateTime.utc(2026, 7, 23, 10),
      duration: const Duration(minutes: 30),
      timeZone: 'Asia/Shanghai',
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const ['external-calendar'],
      createdAt: DateTime.utc(2026, 7, 23, 8),
      updatedAt: DateTime.utc(2026, 7, 23, 8),
      sourceConversationId: null,
      externalSourceId: 'system-calendar',
      externalEventId: 'event-1',
      isReadOnly: true,
      lastImportedAt: DateTime.utc(2026, 7, 23, 8),
    );
    await repository.save(
      PlannerSnapshot.empty().copyWith(items: [externalItem]),
    );
  });

  test('update rejects read-only external items', () async {
    await expectLater(
      service.update(externalItem.copyWith(title: '改标题')),
      throwsA(
        isA<StateError>().having(
          (error) => error.message,
          'message',
          contains('read-only external item'),
        ),
      ),
    );

    final snapshot = await repository.load();
    expect(snapshot.items.single.title, '外部会议');
    expect(snapshot.operations, isEmpty);
  });

  test('complete rejects read-only external items and does not reward farm', () async {
    await expectLater(
      service.complete(externalItem.id),
      throwsA(isA<StateError>()),
    );

    final snapshot = await repository.load();
    expect(snapshot.items.single.status, ItemStatus.open);
    expect(snapshot.farm, FarmState.initial());
    expect(snapshot.operations, isEmpty);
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

```bash
cd hj_time/apps/claudian_planner && flutter test test/application/planner_service_readonly_test.dart
```

Expected: FAIL because update and complete currently mutate imported items.

- [ ] **Step 3: Add persisted-item read-only checks**

In `hj_time/apps/claudian_planner/lib/application/planner_service.dart`, change `update()` to find the existing item first and reject read-only state:

```dart
  Future<PlannerSnapshot> update(PlannerItem item) async {
    final before = await repository.load();
    final existing = before.items
        .where((candidate) => candidate.id == item.id)
        .firstOrNull;
    if (existing == null) {
      throw StateError('No item exists with id ${item.id}.');
    }
    if (existing.isReadOnly) {
      throw StateError('Cannot update read-only external item ${item.id}.');
    }
    final updated = item.copyWith(updatedAt: now());
    return _saveMutation(
      before,
      before.copyWith(
        items: [
          for (final current in before.items)
            if (current.id == item.id) updated else current,
        ],
      ),
      OperationKind.update,
    );
  }
```

Add this guard in `complete()` immediately after the missing-item check:

```dart
    if (item.isReadOnly) {
      throw StateError('Cannot complete read-only external item $itemId.');
    }
```

- [ ] **Step 4: Run focused verification**

```bash
cd hj_time/apps/claudian_planner && dart format lib/application/planner_service.dart test/application/planner_service_readonly_test.dart && flutter test test/application/planner_service_readonly_test.dart test/application/planner_service_test.dart
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/planner_service.dart hj_time/apps/claudian_planner/test/application/planner_service_readonly_test.dart
git commit -m "feat: protect readonly calendar imports"
```

## Task 3: Add CalendarConnector and CalendarImportService

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/calendar/calendar_event.dart`
- Create: `hj_time/apps/claudian_planner/lib/calendar/calendar_connector.dart`
- Create: `hj_time/apps/claudian_planner/lib/calendar/calendar_import_service.dart`
- Modify: `hj_time/apps/claudian_planner/lib/domain/operation.dart`
- Test: `hj_time/apps/claudian_planner/test/calendar/calendar_import_service_test.dart`

**Interfaces:**
- Consumes: `PlannerRepository`, `PlannerSnapshot`, `PlannerItem` external fields.
- Produces:
  - `CalendarEvent({required id, required title, required startsAt, DateTime? endsAt, required timeZone})`
  - `abstract class CalendarConnector { String get sourceId; Future<List<CalendarEvent>> events({required DateTime from, required DateTime to}); }`
  - `OperationKind.importCalendar`
  - `CalendarImportService.importRange({required DateTime from, required DateTime to}) -> Future<ImportSummary>`
  - `ImportSummary(added, updated, removed, skipped, errorMessage)`.

- [ ] **Step 1: Write failing import service tests**

Create `hj_time/apps/claudian_planner/test/calendar/calendar_import_service_test.dart`:

```dart
import 'package:claudian_planner/calendar/calendar_connector.dart';
import 'package:claudian_planner/calendar/calendar_event.dart';
import 'package:claudian_planner/calendar/calendar_import_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/operation.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late MemoryRepository repository;
  late FakeCalendarConnector connector;
  late CalendarImportService service;
  final importedAt = DateTime.utc(2026, 7, 23, 8);

  setUp(() {
    repository = MemoryRepository();
    connector = FakeCalendarConnector(sourceId: 'system-calendar');
    service = CalendarImportService(
      repository: repository,
      connector: connector,
      now: () => importedAt,
      nextOperationId: () => 'operation-import',
    );
  });

  test('adds new external events as read-only planner items', () async {
    connector.eventsToReturn = [
      CalendarEvent(
        id: 'event-1',
        title: '设计评审',
        startsAt: DateTime.utc(2026, 7, 24, 2),
        endsAt: DateTime.utc(2026, 7, 24, 3),
        timeZone: 'Asia/Shanghai',
      ),
    ];

    final summary = await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    final item = (await repository.load()).items.single;
    expect(summary.added, 1);
    expect(summary.updated, 0);
    expect(item.id, 'system-calendar-event-1');
    expect(item.type, ItemType.calendar);
    expect(item.title, '设计评审');
    expect(item.duration, const Duration(hours: 1));
    expect(item.isReadOnly, isTrue);
    expect(item.externalKey, 'system-calendar:event-1');
    expect(item.externalRemovedAt, isNull);
    final snapshot = await repository.load();
    expect(snapshot.operations.single.kind, OperationKind.importCalendar);
  });

  test('updates matching external events without duplicating them', () async {
    connector.eventsToReturn = [
      CalendarEvent(
        id: 'event-1',
        title: '旧标题',
        startsAt: DateTime.utc(2026, 7, 24, 2),
        endsAt: DateTime.utc(2026, 7, 24, 3),
        timeZone: 'Asia/Shanghai',
      ),
    ];
    await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    connector.eventsToReturn = [
      CalendarEvent(
        id: 'event-1',
        title: '新标题',
        startsAt: DateTime.utc(2026, 7, 24, 4),
        endsAt: DateTime.utc(2026, 7, 24, 5),
        timeZone: 'Asia/Shanghai',
      ),
    ];
    final summary = await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    final snapshot = await repository.load();
    expect(summary.added, 0);
    expect(summary.updated, 1);
    expect(snapshot.items, hasLength(1));
    expect(snapshot.items.single.title, '新标题');
    expect(snapshot.items.single.scheduledAt, DateTime.utc(2026, 7, 24, 4));
  });

  test('marks missing previously imported events as externally removed', () async {
    connector.eventsToReturn = [
      CalendarEvent(
        id: 'event-1',
        title: '会消失的会议',
        startsAt: DateTime.utc(2026, 7, 24, 2),
        endsAt: null,
        timeZone: 'Asia/Shanghai',
      ),
    ];
    await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    connector.eventsToReturn = const [];
    final summary = await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    final item = (await repository.load()).items.single;
    expect(summary.removed, 1);
    expect(item.externalRemovedAt, importedAt);
  });

  test('connector failure returns error summary without mutating snapshot', () async {
    await repository.save(
      PlannerSnapshot.empty().copyWith(
        items: [localItem('local-1', '保留本地事项')],
      ),
    );
    connector.error = CalendarConnectorException('没有日历权限');

    final summary = await service.importRange(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    final snapshot = await repository.load();
    expect(summary.errorMessage, '没有日历权限');
    expect(snapshot.items.single.title, '保留本地事项');
  });
}

PlannerItem localItem(String id, String title) => PlannerItem(
      id: id,
      type: ItemType.todo,
      title: title,
      scheduledAt: null,
      duration: null,
      timeZone: null,
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const [],
      createdAt: DateTime.utc(2026, 7, 23),
      updatedAt: DateTime.utc(2026, 7, 23),
      sourceConversationId: null,
    );

class FakeCalendarConnector implements CalendarConnector {
  FakeCalendarConnector({required this.sourceId});

  @override
  final String sourceId;

  List<CalendarEvent> eventsToReturn = const [];
  CalendarConnectorException? error;

  @override
  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  }) async {
    final failure = error;
    if (failure != null) throw failure;
    return eventsToReturn;
  }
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

```bash
cd hj_time/apps/claudian_planner && flutter test test/calendar/calendar_import_service_test.dart
```

Expected: FAIL because the calendar files do not exist.

- [ ] **Step 3: Implement calendar event and connector types**

Create `hj_time/apps/claudian_planner/lib/calendar/calendar_event.dart`:

```dart
class CalendarEvent {
  const CalendarEvent({
    required this.id,
    required this.title,
    required this.startsAt,
    required this.endsAt,
    required this.timeZone,
  });

  final String id;
  final String title;
  final DateTime startsAt;
  final DateTime? endsAt;
  final String timeZone;
}
```

Create `hj_time/apps/claudian_planner/lib/calendar/calendar_connector.dart`:

```dart
import 'calendar_event.dart';

abstract class CalendarConnector {
  String get sourceId;

  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  });
}

class CalendarConnectorException implements Exception {
  CalendarConnectorException(this.message);
  final String message;

  @override
  String toString() => message;
}
```

- [ ] **Step 4: Implement import service**

First update `hj_time/apps/claudian_planner/lib/domain/operation.dart`:

```dart
enum OperationKind { create, update, complete, importCalendar }
```

Then create `hj_time/apps/claudian_planner/lib/calendar/calendar_import_service.dart`:

```dart
import '../domain/item.dart';
import '../domain/operation.dart';
import '../domain/planner_repository.dart';
import 'calendar_connector.dart';
import 'calendar_event.dart';

class ImportSummary {
  const ImportSummary({
    required this.added,
    required this.updated,
    required this.removed,
    required this.skipped,
    this.errorMessage,
  });

  final int added;
  final int updated;
  final int removed;
  final int skipped;
  final String? errorMessage;

  bool get succeeded => errorMessage == null;
}

class CalendarImportService {
  CalendarImportService({
    required this.repository,
    required this.connector,
    required this.now,
    required this.nextOperationId,
  });

  final PlannerRepository repository;
  final CalendarConnector connector;
  final DateTime Function() now;
  final String Function() nextOperationId;

  Future<ImportSummary> importRange({
    required DateTime from,
    required DateTime to,
  }) async {
    final List<CalendarEvent> events;
    try {
      events = await connector.events(from: from, to: to);
    } on CalendarConnectorException catch (error) {
      return ImportSummary(
        added: 0,
        updated: 0,
        removed: 0,
        skipped: 0,
        errorMessage: error.message,
      );
    }

    final importedAt = now();
    final before = await repository.load();
    final items = [...before.items];
    final seenKeys = <String>{};
    var added = 0;
    var updated = 0;
    var skipped = 0;

    for (final event in events) {
      if (event.id.trim().isEmpty || event.title.trim().isEmpty) {
        skipped += 1;
        continue;
      }
      final key = '${connector.sourceId}:${event.id}';
      seenKeys.add(key);
      final index = items.indexWhere((item) => item.externalKey == key);
      final duration = event.endsAt == null
          ? null
          : event.endsAt!.difference(event.startsAt);
      if (index == -1) {
        added += 1;
        items.add(
          PlannerItem(
            id: '${connector.sourceId}-${event.id}',
            type: ItemType.calendar,
            title: event.title,
            scheduledAt: event.startsAt,
            duration: duration,
            timeZone: event.timeZone,
            priority: null,
            recurrence: null,
            status: ItemStatus.open,
            tags: const ['external-calendar'],
            createdAt: importedAt,
            updatedAt: importedAt,
            sourceConversationId: null,
            externalSourceId: connector.sourceId,
            externalEventId: event.id,
            isReadOnly: true,
            lastImportedAt: importedAt,
          ),
        );
      } else {
        final existing = items[index];
        final changed = existing.title != event.title ||
            existing.scheduledAt != event.startsAt ||
            existing.duration != duration ||
            existing.timeZone != event.timeZone ||
            existing.externalRemovedAt != null;
        if (changed) updated += 1;
        items[index] = existing.copyWith(
          title: event.title,
          scheduledAt: event.startsAt,
          duration: duration,
          clearDuration: duration == null,
          timeZone: event.timeZone,
          isReadOnly: true,
          updatedAt: importedAt,
          lastImportedAt: importedAt,
          clearExternalRemovedAt: true,
        );
      }
    }

    var removed = 0;
    for (var index = 0; index < items.length; index += 1) {
      final item = items[index];
      if (item.externalSourceId == connector.sourceId &&
          item.externalKey != null &&
          !seenKeys.contains(item.externalKey) &&
          item.externalRemovedAt == null) {
        removed += 1;
        items[index] = item.copyWith(
          externalRemovedAt: importedAt,
          updatedAt: importedAt,
        );
      }
    }

    final changed = before.copyWith(items: items);
    if (added + updated + removed > 0) {
      final operation = OperationRecord(
        id: nextOperationId(),
        kind: OperationKind.importCalendar,
        createdAt: importedAt,
        before: before.toJson(includeOperations: false),
        after: changed.toJson(includeOperations: false),
      );
      await repository.save(
        changed.copyWith(operations: [...before.operations, operation]),
      );
    } else {
      await repository.save(changed);
    }
    return ImportSummary(
      added: added,
      updated: updated,
      removed: removed,
      skipped: skipped,
    );
  }
}
```

- [ ] **Step 5: Run focused verification**

```bash
cd hj_time/apps/claudian_planner && dart format lib/calendar test/calendar/calendar_import_service_test.dart && flutter test test/calendar/calendar_import_service_test.dart
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/calendar hj_time/apps/claudian_planner/lib/domain/operation.dart hj_time/apps/claudian_planner/test/calendar/calendar_import_service_test.dart
git commit -m "feat: import readonly calendar events"
```

## Task 4: Add a verifiable local ICS connector

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/data/ics_calendar_connector.dart`
- Test: `hj_time/apps/claudian_planner/test/data/ics_calendar_connector_test.dart`

**Interfaces:**
- Consumes: `CalendarConnector`, `CalendarEvent`.
- Produces: `IcsCalendarConnector({required File file, String sourceId = 'system-calendar'})`.

- [ ] **Step 1: Write failing ICS connector tests**

Create `hj_time/apps/claudian_planner/test/data/ics_calendar_connector_test.dart`:

```dart
import 'dart:io';

import 'package:claudian_planner/data/ics_calendar_connector.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('parses VEVENT records in the requested range', () async {
    final dir = await Directory.systemTemp.createTemp('claudian_ics_test');
    addTearDown(() => dir.delete(recursive: true));
    final file = File('${dir.path}/calendar.ics');
    await file.writeAsString('''
BEGIN:VCALENDAR
BEGIN:VEVENT
UID:event-1
SUMMARY:设计评审
DTSTART:20260724T020000Z
DTEND:20260724T030000Z
END:VEVENT
BEGIN:VEVENT
UID:event-2
SUMMARY:范围外会议
DTSTART:20260924T020000Z
DTEND:20260924T030000Z
END:VEVENT
END:VCALENDAR
''');

    final connector = IcsCalendarConnector(file: file);
    final events = await connector.events(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    expect(events, hasLength(1));
    expect(events.single.id, 'event-1');
    expect(events.single.title, '设计评审');
    expect(events.single.startsAt, DateTime.utc(2026, 7, 24, 2));
    expect(events.single.endsAt, DateTime.utc(2026, 7, 24, 3));
    expect(events.single.timeZone, 'UTC');
  });

  test('uses DTSTART as an all-day local midnight when date-only', () async {
    final dir = await Directory.systemTemp.createTemp('claudian_ics_date_test');
    addTearDown(() => dir.delete(recursive: true));
    final file = File('${dir.path}/calendar.ics');
    await file.writeAsString('''
BEGIN:VCALENDAR
BEGIN:VEVENT
UID:day-1
SUMMARY:全天事项
DTSTART;VALUE=DATE:20260725
END:VEVENT
END:VCALENDAR
''');

    final connector = IcsCalendarConnector(file: file);
    final events = await connector.events(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    expect(events.single.startsAt, DateTime(2026, 7, 25));
    expect(events.single.endsAt, isNull);
    expect(events.single.timeZone, 'local');
  });
}
```

- [ ] **Step 2: Run the test and verify it fails**

```bash
cd hj_time/apps/claudian_planner && flutter test test/data/ics_calendar_connector_test.dart
```

Expected: FAIL because `IcsCalendarConnector` does not exist.

- [ ] **Step 3: Implement minimal ICS parsing**

Create `hj_time/apps/claudian_planner/lib/data/ics_calendar_connector.dart`:

```dart
import 'dart:io';

import '../calendar/calendar_connector.dart';
import '../calendar/calendar_event.dart';

class IcsCalendarConnector implements CalendarConnector {
  IcsCalendarConnector({required this.file, this.sourceId = 'system-calendar'});

  final File file;

  @override
  final String sourceId;

  @override
  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  }) async {
    if (!await file.exists()) {
      throw CalendarConnectorException('找不到日历文件：${file.path}');
    }
    final text = await file.readAsString();
    final blocks = _eventBlocks(_unfold(text));
    final parsed = <CalendarEvent>[];
    for (final block in blocks) {
      final event = _parseEvent(block);
      if (event == null) continue;
      if (!event.startsAt.isBefore(from) && !event.startsAt.isAfter(to)) {
        parsed.add(event);
      }
    }
    return parsed;
  }

  String _unfold(String text) => text.replaceAll(RegExp(r'\r?\n[ \t]'), '');

  List<List<String>> _eventBlocks(String text) {
    final blocks = <List<String>>[];
    List<String>? current;
    for (final raw in text.split(RegExp(r'\r?\n'))) {
      final line = raw.trimRight();
      if (line == 'BEGIN:VEVENT') {
        current = <String>[];
      } else if (line == 'END:VEVENT') {
        if (current != null) blocks.add(current);
        current = null;
      } else if (current != null) {
        current.add(line);
      }
    }
    return blocks;
  }

  CalendarEvent? _parseEvent(List<String> lines) {
    final values = <String, String>{};
    for (final line in lines) {
      final colon = line.indexOf(':');
      if (colon == -1) continue;
      final key = line.substring(0, colon).split(';').first;
      values[key] = line.substring(colon + 1);
    }
    final uid = values['UID'];
    final summary = values['SUMMARY'];
    final startText = values['DTSTART'];
    if (uid == null || summary == null || startText == null) return null;
    final startsAt = _parseDate(startText);
    final endText = values['DTEND'];
    return CalendarEvent(
      id: uid,
      title: _unescape(summary),
      startsAt: startsAt,
      endsAt: endText == null ? null : _parseDate(endText),
      timeZone: startText.endsWith('Z') ? 'UTC' : 'local',
    );
  }

  DateTime _parseDate(String value) {
    if (RegExp(r'^\d{8}$').hasMatch(value)) {
      return DateTime(
        int.parse(value.substring(0, 4)),
        int.parse(value.substring(4, 6)),
        int.parse(value.substring(6, 8)),
      );
    }
    final utc = value.endsWith('Z');
    final clean = utc ? value.substring(0, value.length - 1) : value;
    final year = int.parse(clean.substring(0, 4));
    final month = int.parse(clean.substring(4, 6));
    final day = int.parse(clean.substring(6, 8));
    final hour = int.parse(clean.substring(9, 11));
    final minute = int.parse(clean.substring(11, 13));
    final second = int.parse(clean.substring(13, 15));
    return utc
        ? DateTime.utc(year, month, day, hour, minute, second)
        : DateTime(year, month, day, hour, minute, second);
  }

  String _unescape(String value) => value
      .replaceAll(r'\n', '\n')
      .replaceAll(r'\,', ',')
      .replaceAll(r'\;', ';')
      .replaceAll(r'\\', r'\');
}
```

- [ ] **Step 4: Run focused verification**

```bash
cd hj_time/apps/claudian_planner && dart format lib/data/ics_calendar_connector.dart test/data/ics_calendar_connector_test.dart && flutter test test/data/ics_calendar_connector_test.dart
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/data/ics_calendar_connector.dart hj_time/apps/claudian_planner/test/data/ics_calendar_connector_test.dart
git commit -m "feat: read local ics calendar events"
```

## Task 5: Wire calendar import into controller and CLI

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/data/unavailable_calendar_connector.dart`
- Modify: `hj_time/apps/claudian_planner/lib/application/planner_controller.dart`
- Modify: `hj_time/apps/claudian_planner/lib/application/cli_runner.dart`
- Modify: `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`
- Test: `hj_time/apps/claudian_planner/test/cli_calendar_import_test.dart`

**Interfaces:**
- Consumes: `CalendarImportService`, `IcsCalendarConnector`.
- Produces:
  - `PlannerController.importCalendar()` using fixed range `now() - 7 days` through `now() + 30 days`.
  - `PlannerController.lastImportMessage`.
  - CLI command `claudian calendar import --ics <path>`.

- [ ] **Step 1: Write failing CLI import test**

Create `hj_time/apps/claudian_planner/test/cli_calendar_import_test.dart`:

```dart
import 'dart:io';

import 'package:claudian_planner/application/cli_runner.dart';
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('calendar import --ics imports events and prints summary', () async {
    final dir = await Directory.systemTemp.createTemp('claudian_cli_ics_test');
    addTearDown(() => dir.delete(recursive: true));
    final ics = File('${dir.path}/calendar.ics');
    await ics.writeAsString('''
BEGIN:VCALENDAR
BEGIN:VEVENT
UID:event-1
SUMMARY:CLI 导入会议
DTSTART:20260724T020000Z
DTEND:20260724T030000Z
END:VEVENT
END:VCALENDAR
''');

    final repository = MemoryRepository();
    final service = PlannerService(
      repository: repository,
      now: () => DateTime.utc(2026, 7, 23, 9),
      nextOperationId: () => 'operation-cli',
    );

    final result = await runCli(
      ['calendar', 'import', '--ics', ics.path],
      CliDependencies(
        service: service,
        parser: DraftParser(nextId: () => 'local-1'),
        now: () => DateTime.utc(2026, 7, 23, 9),
        timeZone: () => 'Asia/Shanghai',
      ),
    );

    expect(result.exitCode, 0);
    expect(result.stdout, contains('新增 1'));
    expect(result.stdout, contains('更新 0'));
    expect((await repository.load()).items.single.title, 'CLI 导入会议');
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

```bash
cd hj_time/apps/claudian_planner && flutter test test/cli_calendar_import_test.dart
```

Expected: FAIL because the CLI command is not implemented.

- [ ] **Step 3: Add unavailable app connector**

Create `hj_time/apps/claudian_planner/lib/data/unavailable_calendar_connector.dart`:

```dart
import '../calendar/calendar_connector.dart';
import '../calendar/calendar_event.dart';

class UnavailableCalendarConnector implements CalendarConnector {
  const UnavailableCalendarConnector({
    this.sourceId = 'system-calendar',
    this.message = '当前平台暂未启用系统日历读取，你仍可手动创建日程。',
  });

  @override
  final String sourceId;
  final String message;

  @override
  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  }) async {
    throw CalendarConnectorException(message);
  }
}
```

- [ ] **Step 4: Extend PlannerController**

Modify constructor in `hj_time/apps/claudian_planner/lib/application/planner_controller.dart` to accept an optional import service:

```dart
import '../calendar/calendar_import_service.dart';
```

Add field and state:

```dart
  final CalendarImportService? calendarImportService;
  String? lastImportMessage;
```

Add constructor parameter:

```dart
    this.calendarImportService,
```

Add method:

```dart
  Future<void> importCalendar() async {
    final importer = calendarImportService;
    if (importer == null) {
      lastImportMessage = '当前平台暂未启用系统日历读取，你仍可手动创建日程。';
      notifyListeners();
      return;
    }
    final summary = await importer.importRange(
      from: now().subtract(const Duration(days: 7)),
      to: now().add(const Duration(days: 30)),
    );
    if (summary.succeeded) {
      _snapshot = await service.snapshot();
      lastImportMessage =
          '已导入系统日历：新增 ${summary.added} 个，更新 ${summary.updated} 个，外部移除 ${summary.removed} 个。';
    } else {
      lastImportMessage = summary.errorMessage;
    }
    notifyListeners();
  }
```

- [ ] **Step 5: Extend CLI**

In `hj_time/apps/claudian_planner/lib/application/cli_runner.dart`, add imports:

```dart
import 'dart:io';

import '../calendar/calendar_import_service.dart';
import '../data/ics_calendar_connector.dart';
```

Update usage strings to include calendar import:

```dart
'Usage: claudian <add|list|complete|undo|calendar import --ics <path>>'
```

Add a `calendar` case before `default`:

```dart
    case 'calendar':
      if (arguments.length != 4 ||
          arguments[1] != 'import' ||
          arguments[2] != '--ics') {
        return const CliResult(
          2,
          'Usage: claudian calendar import --ics <path>',
        );
      }
      final importer = CalendarImportService(
        repository: dependencies.service.repository,
        connector: IcsCalendarConnector(file: File(arguments[3])),
        now: dependencies.now,
        nextOperationId: () =>
            'calendar-import-${DateTime.now().microsecondsSinceEpoch}',
      );
      final summary = await importer.importRange(
        from: dependencies.now().subtract(const Duration(days: 7)),
        to: dependencies.now().add(const Duration(days: 30)),
      );
      if (!summary.succeeded) {
        return CliResult(1, summary.errorMessage!);
      }
      return CliResult(
        0,
        '已导入系统日历：新增 ${summary.added} 个，更新 ${summary.updated} 个，外部移除 ${summary.removed} 个，跳过 ${summary.skipped} 个。',
      );
```

- [ ] **Step 6: Wire default app importer**

In `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`, import:

```dart
import '../calendar/calendar_import_service.dart';
import 'unavailable_calendar_connector.dart';
```

When constructing `PlannerController`, pass:

```dart
calendarImportService: CalendarImportService(
  repository: repository,
  connector: const UnavailableCalendarConnector(),
  now: DateTime.now,
  nextOperationId: () =>
      'calendar-import-${DateTime.now().microsecondsSinceEpoch}',
),
```

- [ ] **Step 7: Run focused verification**

```bash
cd hj_time/apps/claudian_planner && dart format lib/application lib/data test/cli_calendar_import_test.dart && flutter test test/cli_calendar_import_test.dart test/application/planner_controller_test.dart test/cli_test.dart
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/application/planner_controller.dart hj_time/apps/claudian_planner/lib/application/cli_runner.dart hj_time/apps/claudian_planner/lib/data/planner_factory.dart hj_time/apps/claudian_planner/lib/data/unavailable_calendar_connector.dart hj_time/apps/claudian_planner/test/cli_calendar_import_test.dart
git commit -m "feat: wire calendar import actions"
```

## Task 6: Show imported events safely in board and chat UI

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/presentation/board_page.dart`
- Modify: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`
- Test: `hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart`

**Interfaces:**
- Consumes: `PlannerItem.isReadOnly`, `externalSourceId`, `externalRemovedAt`, `PlannerController.importCalendar()`, `PlannerController.lastImportMessage`.
- Produces: board badges `外部日历`, `只读`, `外部已移除`; no `完成` button for read-only events; chat import button labeled `导入日历`.

- [ ] **Step 1: Write failing board widget test**

Create `hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart`:

```dart
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/operation.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/board_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('external readonly events show badges and no complete button', (tester) async {
    final repository = MemoryRepository();
    final external = PlannerItem(
      id: 'system-calendar-event-1',
      type: ItemType.calendar,
      title: '外部会议',
      scheduledAt: DateTime.utc(2026, 7, 24, 2),
      duration: const Duration(hours: 1),
      timeZone: 'Asia/Shanghai',
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const ['external-calendar'],
      createdAt: DateTime.utc(2026, 7, 23),
      updatedAt: DateTime.utc(2026, 7, 23),
      sourceConversationId: null,
      externalSourceId: 'system-calendar',
      externalEventId: 'event-1',
      isReadOnly: true,
      lastImportedAt: DateTime.utc(2026, 7, 23),
    );
    await repository.save(PlannerSnapshot.empty().copyWith(items: [external]));
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime.utc(2026, 7, 23),
        nextOperationId: () => 'operation-ui',
      ),
      parser: DraftParser(nextId: () => 'local-1'),
      now: () => DateTime.utc(2026, 7, 23),
      timeZone: () => 'Asia/Shanghai',
    );
    await controller.refresh();

    await tester.pumpWidget(MaterialApp(home: BoardPage(controller: controller)));

    expect(find.text('外部会议'), findsOneWidget);
    expect(find.text('外部日历'), findsOneWidget);
    expect(find.text('只读'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '完成'), findsNothing);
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

```bash
cd hj_time/apps/claudian_planner && flutter test test/presentation/board_external_event_test.dart
```

Expected: FAIL because badges are not displayed and completion button is still shown.

- [ ] **Step 3: Update board item rendering**

In `hj_time/apps/claudian_planner/lib/presentation/board_page.dart`, replace the `ListTile` inside `_section()` with:

```dart
        ListTile(
          title: Text(item.title),
          subtitle: Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              Text(item.type.name),
              if (item.externalSourceId != null)
                const Chip(label: Text('外部日历')),
              if (item.isReadOnly) const Chip(label: Text('只读')),
              if (item.externalRemovedAt != null)
                const Chip(label: Text('外部已移除')),
            ],
          ),
          trailing: item.status == ItemStatus.open && !item.isReadOnly
              ? TextButton(
                  onPressed: () => controller.complete(item.id),
                  child: const Text('完成'),
                )
              : null,
        ),
```

- [ ] **Step 4: Add chat import button and message**

In `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`, add this widget above the text input `Row`:

```dart
              if (widget.controller.lastImportMessage != null)
                Align(
                  alignment: Alignment.centerLeft,
                  child: Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Text(widget.controller.lastImportMessage!),
                  ),
                ),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: widget.controller.importCalendar,
                  icon: const Icon(Icons.calendar_month),
                  label: const Text('导入日历'),
                ),
              ),
```

Place it after `Expanded(...)` and before the existing message input row.

- [ ] **Step 5: Run focused verification**

```bash
cd hj_time/apps/claudian_planner && dart format lib/presentation test/presentation/board_external_event_test.dart && flutter test test/presentation/board_external_event_test.dart test/presentation/chat_page_test.dart test/smoke_test.dart
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add hj_time/apps/claudian_planner/lib/presentation/board_page.dart hj_time/apps/claudian_planner/lib/presentation/chat_page.dart hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart
git commit -m "feat: show readonly calendar imports"
```

## Task 7: Full regression, documentation update, and merge readiness

**Files:**
- Modify: `hj_time/docs/2026-07-23-claudian-calendar-readonly-import-design.md`
- Modify: `hj_time/docs/2026-07-23-claudian-calendar-readonly-import-plan.md`

**Interfaces:**
- Consumes: all previous tasks.
- Produces: verified branch with docs updated to mention the first connector is local `.ics`-based and app default is unavailable until native platform calendar adapters are added.

- [ ] **Step 1: Run full tests**

```bash
cd hj_time/apps/claudian_planner && flutter test
```

Expected: all tests PASS.

- [ ] **Step 2: Run static analysis**

```bash
cd hj_time/apps/claudian_planner && dart analyze
```

Expected: `No issues found!`

- [ ] **Step 3: Build Linux bundle using the known working CMake prefix**

```bash
cd hj_time/apps/claudian_planner
build_dir="$PWD/build/linux/x64/debug"
cmake -S linux -B "$build_dir" -DCMAKE_BUILD_TYPE=Debug -DCMAKE_INSTALL_PREFIX="$build_dir/bundle"
cmake --build "$build_dir"
cmake --install "$build_dir"
test -x "$build_dir/bundle/claudian_planner"
```

Expected: command exits 0 and the bundle executable exists.

- [ ] **Step 4: Update docs with implementation note**

Append this section to `hj_time/docs/2026-07-23-claudian-calendar-readonly-import-design.md`:

```markdown
## 11. Implementation Note

The first verifiable connector is a local `.ics` reader exposed through CLI as `claudian calendar import --ics <path>`. The Flutter app wires an unavailable system-calendar connector by default so users get a clear message instead of a broken permission flow. Native Android, iOS, macOS, Windows, and Linux calendar adapters remain future connector implementations behind the same `CalendarConnector` interface.
```

- [ ] **Step 5: Commit final docs**

```bash
git add hj_time/docs/2026-07-23-claudian-calendar-readonly-import-design.md hj_time/docs/2026-07-23-claudian-calendar-readonly-import-plan.md
git commit -m "docs: update calendar import implementation notes"
```

- [ ] **Step 6: Confirm merge readiness**

```bash
git status --short
git log --oneline -8
```

Expected: working tree has no source changes from the feature branch except unrelated Obsidian plugin state if it existed before execution.

## Execution Note

During execution, Linux bundle verification used `flutter build linux --debug --no-pub` after moving an old manual CMake cache aside. This generated `linux/flutter/ephemeral/generated_config.cmake` and produced `build/linux/x64/debug/bundle/claudian_planner`. An additional independent manual CMake build was not used as the acceptance signal because Flutter 3.44's generated backend command requires the exact Flutter tool invocation context.
