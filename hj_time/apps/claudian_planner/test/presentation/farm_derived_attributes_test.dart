import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/farm.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/farm_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('farm derives sunlight/water from completed items', (tester) async {
    final repository = MemoryRepository();
    final now = DateTime.utc(2026, 7, 23);

    final items = [
      PlannerItem(
        id: 'c1',
        type: ItemType.calendar,
        title: '日程1',
        scheduledAt: DateTime.utc(2026, 7, 23, 2),
        duration: const Duration(hours: 1),
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.completed,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
      PlannerItem(
        id: 'c2',
        type: ItemType.calendar,
        title: '日程2',
        scheduledAt: DateTime.utc(2026, 7, 23, 4),
        duration: const Duration(hours: 1),
        timeZone: 'Asia/Shanghai',
        priority: null,
        recurrence: null,
        status: ItemStatus.completed,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
      PlannerItem(
        id: 't1',
        type: ItemType.todo,
        title: '待办1',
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
      PlannerItem(
        id: 'open-todo',
        type: ItemType.todo,
        title: '未完成',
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
    ];
    // farm 有 1 点养分，确保走非空路径
    final farm = FarmState(nutrients: 1, growthStage: 0, isVisible: true);
    await repository.save(
      PlannerSnapshot.empty().copyWith(items: items, farm: farm),
    );

    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => now,
        nextOperationId: () => 'op',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => now,
      timeZone: () => 'Asia/Shanghai',
    );
    await controller.refresh();

    await tester.pumpWidget(MaterialApp(home: FarmPage(controller: controller)));

    // 阳光 = 2 个 completed calendar
    final sunlightText = tester.widget<Text>(find.byKey(const ValueKey('sunlight-value')));
    expect(sunlightText.data, '2');
    // 水分 = 1 个 completed todo
    final waterText = tester.widget<Text>(find.byKey(const ValueKey('water-value')));
    expect(waterText.data, '1');
    // 养分 = farm.nutrients = 1
    final nutrientsText = tester.widget<Text>(find.byKey(const ValueKey('nutrients-value')));
    expect(nutrientsText.data, '1');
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
