import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/farm.dart';
import 'package:claudian_planner/domain/item.dart';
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

  test(
    'complete rejects read-only external items and does not reward farm',
    () async {
      await expectLater(
        service.complete(externalItem.id),
        throwsA(isA<StateError>()),
      );

      final snapshot = await repository.load();
      expect(snapshot.items.single.status, ItemStatus.open);
      expect(snapshot.farm, FarmState.initial());
      expect(snapshot.operations, isEmpty);
    },
  );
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
