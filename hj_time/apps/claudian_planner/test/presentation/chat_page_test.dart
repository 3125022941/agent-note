import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/chat_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows confirmation before persisting a parsed message', (
    tester,
  ) async {
    final repository = _MemoryRepository();
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23),
        nextOperationId: () => 'op',
      ),
      parser: DraftParser(),
      now: () => DateTime(2026, 7, 23),
      timeZone: () => 'Asia/Shanghai',
    );
    await tester.pumpWidget(
      MaterialApp(home: ChatPage(controller: controller)),
    );

    await tester.enterText(find.byType(TextField), '明晚 8 点健身');
    await tester.tap(find.text('发送'));
    await tester.pump();
    expect(find.text('确认'), findsOneWidget);
    expect((await repository.load()).items, isEmpty);

    await tester.tap(find.text('确认'));
    await tester.pump();
    expect((await repository.load()).items, hasLength(1));
  });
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
