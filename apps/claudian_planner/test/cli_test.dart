import 'package:claudian_planner/application/cli_runner.dart';
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'add prints a draft and does not persist until --confirm is present',
    () async {
      final repository = _MemoryRepository();
      final service = PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23),
        nextOperationId: () => 'op',
      );
      final dependencies = CliDependencies(
        service: service,
        parser: DraftParser(),
        now: () => DateTime(2026, 7, 23),
        timeZone: () => 'Asia/Shanghai',
      );

      final draft = await runCli(['add', '明晚 8 点健身'], dependencies);
      expect(draft.exitCode, 0);
      expect(draft.stdout, contains('CONFIRM REQUIRED'));
      expect((await service.snapshot()).items, isEmpty);

      await runCli(['add', '--confirm', '明晚 8 点健身'], dependencies);
      expect((await service.snapshot()).items, hasLength(1));
    },
  );
}

class _MemoryRepository implements PlannerRepository {
  PlannerSnapshot value = PlannerSnapshot.empty();
  @override
  Future<void> clear() async => value = PlannerSnapshot.empty();
  @override
  Future<PlannerSnapshot> load() async => value;
  @override
  Future<void> save(PlannerSnapshot snapshot) async => value = snapshot;
}
