import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/planner_controller_base.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/board_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('board renders four sections with correct items', (tester) async {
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

    final controller = _FakePlannerController(
      snapshotValue: PlannerSnapshot.empty().copyWith(items: items),
      nowValue: () => now,
    );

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
