import '../domain/item.dart';
import '../domain/operation.dart';
import '../domain/planner_repository.dart';

class PlannerService {
  PlannerService({
    required PlannerRepository repository,
    required DateTime Function() now,
    required String Function() nextOperationId,
  }) : _repository = repository,
       _now = now,
       _nextOperationId = nextOperationId;

  final PlannerRepository _repository;
  final DateTime Function() _now;
  final String Function() _nextOperationId;

  Future<PlannerSnapshot> snapshot() => _repository.load();

  Future<PlannerSnapshot> create(PlannerItem item) async {
    final before = await _repository.load();
    if (before.items.any((existing) => existing.id == item.id)) {
      throw StateError('An item with id ${item.id} already exists.');
    }
    return _saveMutation(
      before,
      before.copyWith(items: [...before.items, item]),
      OperationKind.create,
    );
  }

  Future<PlannerSnapshot> update(PlannerItem item) async {
    final before = await _repository.load();
    if (!before.items.any((existing) => existing.id == item.id)) {
      throw StateError('No item exists with id ${item.id}.');
    }
    final updated = item.copyWith(updatedAt: _now());
    return _saveMutation(
      before,
      before.copyWith(
        items: [
          for (final existing in before.items)
            if (existing.id == item.id) updated else existing,
        ],
      ),
      OperationKind.update,
    );
  }

  Future<PlannerSnapshot> complete(String itemId) async {
    final before = await _repository.load();
    final item = before.items
        .where((candidate) => candidate.id == itemId)
        .firstOrNull;
    if (item == null) throw StateError('No item exists with id $itemId.');
    if (item.status == ItemStatus.completed) return before;

    final completed = item.copyWith(
      status: ItemStatus.completed,
      updatedAt: _now(),
    );
    return _saveMutation(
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
  }

  Future<PlannerSnapshot> undoLast() async {
    final current = await _repository.load();
    if (current.operations.isEmpty) return current;
    final last = current.operations.last;
    final restored = PlannerSnapshot.fromJson(last.before).copyWith(
      operations: current.operations.sublist(0, current.operations.length - 1),
    );
    await _repository.save(restored);
    return restored;
  }

  Future<PlannerSnapshot> _saveMutation(
    PlannerSnapshot before,
    PlannerSnapshot changed,
    OperationKind kind,
  ) async {
    final operation = OperationRecord(
      id: _nextOperationId(),
      kind: kind,
      createdAt: _now(),
      before: before.toJson(includeOperations: false),
      after: changed.toJson(includeOperations: false),
    );
    final next = changed.copyWith(
      operations: [...before.operations, operation],
    );
    await _repository.save(next);
    return next;
  }
}
