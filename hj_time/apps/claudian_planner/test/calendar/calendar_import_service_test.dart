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

  test(
    'marks missing previously imported events as externally removed',
    () async {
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
    },
  );

  test(
    'connector failure returns error summary without mutating snapshot',
    () async {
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
    },
  );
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
