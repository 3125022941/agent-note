import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/board_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('board renders four sections with correct items', (tester) async {
    final repository = MemoryRepository();
    final now = DateTime.utc(2026, 7, 23, 4); // 北京时间 7/23 中午
    final today = DateTime.utc(2026, 7, 23, 10); // 7/23 18:00 北京
    final future = DateTime.utc(2026, 7, 26, 2); // 7/26 10:00 北京，3 天后

    final items = [
      PlannerItem(
        id: 'cal-today',
        type: ItemType.calendar,
        title: '今天健身',
        scheduledAt: today,
        duration: const Duration(hours: 1),
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.open,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
      PlannerItem(
        id: 'cal-future',
        type: ItemType.calendar,
        title: '三天后开会',
        scheduledAt: future,
        duration: const Duration(hours: 1),
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.open,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
      PlannerItem(
        id: 'todo-inbox',
        type: ItemType.todo,
        title: '买菜',
        scheduledAt: null,
        duration: null,
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.open,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
      PlannerItem(
        id: 'todo-done',
        type: ItemType.todo,
        title: '写报告',
        scheduledAt: null,
        duration: null,
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.completed,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
    ];
    await repository.save(PlannerSnapshot.empty().copyWith(items: items));

    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => now,
        nextOperationId: () => 'op-1',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => now,
      timeZone: () => 'Asia/Shanghai',
    );
    await controller.refresh();

    await tester.pumpWidget(MaterialApp(home: BoardPage(controller: controller)));

    // 四个分区标题都在
    expect(find.text('今日 · 1 项'), findsOneWidget);
    expect(find.text('即将到来 · 1 项'), findsOneWidget);
    expect(find.text('待办 · 1 项'), findsOneWidget);
    expect(find.text('已完成 · 1 项'), findsOneWidget);

    // 对应项落在正确分区
    expect(find.text('今天健身'), findsOneWidget);
    expect(find.text('三天后开会'), findsOneWidget);
    expect(find.text('买菜'), findsOneWidget);
    expect(find.text('写报告'), findsOneWidget);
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
