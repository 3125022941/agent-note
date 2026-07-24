import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/planner_controller_base.dart';
import 'package:claudian_planner/domain/farm.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/farm_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('farm derives sunlight/water from completed items', (tester) async {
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
    final controller = _FakePlannerController(
      snapshotValue: PlannerSnapshot.empty().copyWith(items: items, farm: farm),
      nowValue: () => now,
    );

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

class _FakePlannerController extends PlannerControllerBase {
  _FakePlannerController({required this.snapshotValue, required this.nowValue});

  PlannerSnapshot snapshotValue;
  final DateTime Function() nowValue;

  @override
  PlannerSnapshot get snapshot => snapshotValue;
  @override
  List<ConversationMessage> get messages => const [];
  @override
  bool get isSendingMessage => false;
  @override
  String? get lastImportMessage => null;
  @override
  DateTime Function() get now => nowValue;
  @override
  String Function() get timeZone => () => 'Asia/Shanghai';
  @override
  Future<void> refresh() async {}
  @override
  Future<void> submitMessage(String message) async {}
  @override
  Future<void> complete(String id) async {}
  @override
  Future<void> undoLast() async {}
  @override
  Future<void> importCalendar() async {}
}
