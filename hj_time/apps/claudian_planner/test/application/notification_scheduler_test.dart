import 'package:claudian_planner/application/notification_scheduler.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('ignores items without a future scheduled time', () async {
    final gateway = _Gateway();
    final scheduler = NotificationScheduler(
      gateway: gateway,
      now: () => DateTime.utc(2026, 7, 23),
    );
    await scheduler.schedule(_item(null));
    await scheduler.schedule(_item(DateTime.utc(2026, 7, 22)));
    expect(gateway.scheduled, isEmpty);
  });
}

PlannerItem _item(DateTime? time) => PlannerItem(
  id: 'item-1',
  type: ItemType.calendar,
  title: 'Workout',
  scheduledAt: time,
  duration: null,
  timeZone: 'UTC',
  priority: null,
  recurrence: null,
  status: ItemStatus.open,
  tags: const [],
  createdAt: DateTime.utc(2026, 7, 20),
  updatedAt: DateTime.utc(2026, 7, 20),
  sourceConversationId: null,
);

class _Gateway implements NotificationGateway {
  final scheduled = <String>[];
  @override
  Future<void> cancel(int id) async {}
  @override
  Future<void> schedule({
    required int id,
    required DateTime at,
    required String title,
    required String body,
  }) async => scheduled.add(title);
}
