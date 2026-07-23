import '../domain/item.dart';
import '../domain/operation.dart';
import '../domain/planner_repository.dart';
import 'notification_scheduler.dart';

class PlannerService {
  PlannerService({
    required this.repository,
    required this.now,
    required this.nextOperationId,
    this.notifications,
  });

  final PlannerRepository repository;
  final DateTime Function() now;
  final String Function() nextOperationId;
  final NotificationScheduler? notifications;

  Future<PlannerSnapshot> snapshot() => repository.load();

  Future<PlannerSnapshot> create(PlannerItem item) async {
    final before = await repository.load();
    if (before.items.any((existing) => existing.id == item.id)) {
      throw StateError('An item with id ${item.id} already exists.');
    }
    final next = await _saveMutation(
      before,
      before.copyWith(items: [...before.items, item]),
      OperationKind.create,
    );
    await notifications?.schedule(item);
    return next;
  }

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

  Future<PlannerSnapshot> complete(String itemId) async {
    final before = await repository.load();
    final item = before.items
        .where((candidate) => candidate.id == itemId)
        .firstOrNull;
    if (item == null) throw StateError('No item exists with id $itemId.');
    if (item.isReadOnly) {
      throw StateError('Cannot complete read-only external item $itemId.');
    }
    if (item.status == ItemStatus.completed) return before;

    final completed = item.copyWith(
      status: ItemStatus.completed,
      updatedAt: now(),
    );
    final next = await _saveMutation(
      before,
      before.copyWith(
        items: [
          for (final existing in before.items)
            if (existing.id == itemId) completed else existing,
        ],
        farm: before.farm.rewardForCompletion(),
      ),
      OperationKind.complete,
    );
    await notifications?.cancel(itemId);
    return next;
  }

  Future<PlannerSnapshot> undoLast() async {
    final current = await repository.load();
    if (current.operations.isEmpty) return current;
    final last = current.operations.last;
    final restored = PlannerSnapshot.fromJson(last.before).copyWith(
      operations: current.operations.sublist(0, current.operations.length - 1),
    );
    await repository.save(restored);
    return restored;
  }

  Future<PlannerSnapshot> _saveMutation(
    PlannerSnapshot before,
    PlannerSnapshot changed,
    OperationKind kind,
  ) async {
    final operation = OperationRecord(
      id: nextOperationId(),
      kind: kind,
      createdAt: now(),
      before: before.toJson(includeOperations: false),
      after: changed.toJson(includeOperations: false),
    );
    final next = changed.copyWith(
      operations: [...before.operations, operation],
    );
    await repository.save(next);
    return next;
  }
}
