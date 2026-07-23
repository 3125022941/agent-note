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
  testWidgets('external readonly events show badges and no complete button', (
    tester,
  ) async {
    final repository = MemoryRepository();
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
      createdAt: DateTime.utc(2026, 7, 23),
      updatedAt: DateTime.utc(2026, 7, 23),
      sourceConversationId: null,
      externalSourceId: 'system-calendar',
      externalEventId: 'event-1',
      isReadOnly: true,
      lastImportedAt: DateTime.utc(2026, 7, 23),
    );
    await repository.save(PlannerSnapshot.empty().copyWith(items: [external]));
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime.utc(2026, 7, 23),
        nextOperationId: () => 'operation-ui',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => DateTime.utc(2026, 7, 23),
      timeZone: () => 'Asia/Shanghai',
    );
    await controller.refresh();

    await tester.pumpWidget(
      MaterialApp(home: BoardPage(controller: controller)),
    );

    expect(find.text('外部会议'), findsOneWidget);
    expect(find.text('外部日历'), findsOneWidget);
    expect(find.text('只读'), findsOneWidget);
    expect(find.widgetWithText(TextButton, '完成'), findsNothing);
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
