import 'dart:async';

import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('double confirmation of the same draft only creates one item', () async {
    final repository = _DuplicateConfirmRaceRepository();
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

    await controller.submitMessage('明晚 8 点健身');

    await expectLater(
      Future.wait([controller.confirmDraft(), controller.confirmDraft()]),
      completes,
    );

    expect((await repository.load()).items, hasLength(1));
    expect(controller.pendingDraft, isNull);
  });

  test(
    'confirming a draft that already exists clears it without crashing',
    () async {
      final repository = _MemoryRepository();
      final service = PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23, 9),
        nextOperationId: () => 'op-1',
      );
      final controller = PlannerController(
        service: service,
        parser: DraftParser(),
        interpreter: LocalRuleInterpreter(parser: DraftParser()),
        now: () => DateTime(2026, 7, 23, 9),
        timeZone: () => 'Asia/Shanghai',
      );

      await controller.submitMessage('明晚 8 点健身');
      final draft = controller.pendingDraft as DraftReady;
      await service.create(draft.item);

      await expectLater(controller.confirmDraft(), completes);

      expect((await repository.load()).items, hasLength(1));
      expect(controller.pendingDraft, isNull);
    },
  );

  test('does not persist a parsed draft until it is confirmed', () async {
    final repository = _MemoryRepository();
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

    await controller.submitMessage('明晚 8 点健身');
    expect(controller.pendingDraft, isA<DraftReady>());
    expect((await repository.load()).items, isEmpty);

    await controller.confirmDraft();
    expect((await repository.load()).items, hasLength(1));
    expect(controller.pendingDraft, isNull);
  });
}

class _MemoryRepository implements PlannerRepository {
  PlannerSnapshot _value = PlannerSnapshot.empty();
  @override
  Future<void> clear() async => _value = PlannerSnapshot.empty();
  @override
  Future<PlannerSnapshot> load() async => _value;
  @override
  Future<void> save(PlannerSnapshot snapshot) async => _value = snapshot;
}

class _DuplicateConfirmRaceRepository implements PlannerRepository {
  PlannerSnapshot _value = PlannerSnapshot.empty();
  int _loadCount = 0;
  final _firstSave = Completer<void>();

  @override
  Future<void> clear() async => _value = PlannerSnapshot.empty();

  @override
  Future<PlannerSnapshot> load() async {
    _loadCount += 1;
    if (_loadCount == 2) {
      await _firstSave.future;
    }
    return _value;
  }

  @override
  Future<void> save(PlannerSnapshot snapshot) async {
    _value = snapshot;
    if (!_firstSave.isCompleted) {
      _firstSave.complete();
    }
  }
}
