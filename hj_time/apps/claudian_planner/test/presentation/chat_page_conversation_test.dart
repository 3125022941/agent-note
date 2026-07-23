import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/chat_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows user bubble assistant bubble and embedded confirmation', (
    tester,
  ) async {
    final repository = MemoryRepository();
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

    await tester.pumpWidget(
      MaterialApp(home: ChatPage(controller: controller)),
    );
    await tester.enterText(find.byType(TextField), '买菜');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();

    expect(find.text('买菜'), findsWidgets);
    expect(find.textContaining('我理解为'), findsOneWidget);
    expect(find.text('请确认'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, '确认'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '取消'), findsOneWidget);
  });

  testWidgets('keeps only the newest confirmation card visible', (
    tester,
  ) async {
    final repository = MemoryRepository();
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

    await tester.pumpWidget(
      MaterialApp(home: ChatPage(controller: controller)),
    );
    await tester.enterText(find.byType(TextField), '买菜');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '买药');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();

    expect(find.widgetWithText(FilledButton, '确认'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '取消'), findsOneWidget);
  });

  testWidgets('confirmation success appears as assistant message', (
    tester,
  ) async {
    final repository = MemoryRepository();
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

    await tester.pumpWidget(
      MaterialApp(home: ChatPage(controller: controller)),
    );
    await tester.enterText(find.byType(TextField), '买菜');
    await tester.tap(find.text('发送'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, '确认'));
    await tester.pumpAndSettle();

    expect(find.text('已加入你的计划。'), findsOneWidget);
    expect((await repository.load()).items, hasLength(1));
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
