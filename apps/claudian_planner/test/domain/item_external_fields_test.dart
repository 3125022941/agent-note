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
