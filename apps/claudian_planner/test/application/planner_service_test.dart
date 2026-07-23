import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/operation.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late MemoryRepository repository;
  late PlannerService service;
  late PlannerItem item;

  setUp(() {
    repository = MemoryRepository();
    service = PlannerService(
      repository: repository,
      now: () => DateTime.utc(2026, 7, 23, 9),
      nextOperationId: () => 'operation-1',
    );
    item = PlannerItem(
      id: 'item-1',
      type: ItemType.todo,
      title: 'Book dentist',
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
  });

  test('completion records an operation and rewards the farm', () async {
    await service.create(item);
    await service.complete(item.id);

    final snapshot = await service.snapshot();
    expect(snapshot.items.single.status, ItemStatus.completed);
    expect(snapshot.farm.nutrients, 1);
    expect(snapshot.operations.last.kind, OperationKind.complete);
  });

  test('undo restores both the item and farm state', () async {
    await service.create(item);
    await service.complete(item.id);
    await service.undoLast();

    final snapshot = await service.snapshot();
    expect(snapshot.items.single.status, ItemStatus.open);
    expect(snapshot.farm.nutrients, 0);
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
