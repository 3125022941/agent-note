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
        parser: DraftParser(),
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
