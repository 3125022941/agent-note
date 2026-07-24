import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/planner_controller_base.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/board_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('external readonly events show badges and no complete button', (
    tester,
  ) async {
    final now = DateTime.utc(2026, 7, 23);
    final external = PlannerItem(
      id: 'system-calendar-event-1',
      type: ItemType.calendar,
      title: '外部会议',
      scheduledAt: DateTime.utc(2026, 7, 24, 2),
      duration: const Duration(hours: 1),
      timeZone: 'Asia/Shanghai',
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const ['external-calendar'],
      createdAt: now,
      updatedAt: now,
      sourceConversationId: null,
      externalSourceId: 'system-calendar',
      externalEventId: 'event-1',
      isReadOnly: true,
      lastImportedAt: now,
    );
    final controller = _FakePlannerController(
      snapshotValue: PlannerSnapshot.empty().copyWith(items: [external]),
      nowValue: () => now,
    );

    await tester.pumpWidget(
      MaterialApp(home: BoardPage(controller: controller)),
    );

    expect(find.text('外部会议'), findsOneWidget);
    expect(find.text('外部日历'), findsOneWidget);
    expect(find.text('只读'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '完成'), findsNothing);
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
