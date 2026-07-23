import 'dart:async';

import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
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
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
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

  testWidgets('disables confirm while confirmation is being saved', (
    tester,
  ) async {
    final repository = _DelayedSaveRepository();
    final controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => DateTime(2026, 7, 23),
        nextOperationId: () => 'op',
      ),
      parser: DraftParser(),
      interpreter: LocalRuleInterpreter(parser: DraftParser()),
      now: () => DateTime(2026, 7, 23),
      timeZone: () => 'Asia/Shanghai',
    );
    await tester.pumpWidget(
      MaterialApp(home: ChatPage(controller: controller)),
    );

    await tester.enterText(find.byType(TextField), '明晚 8 点健身');
    await tester.tap(find.text('发送'));
    await tester.pump();

    await tester.tap(find.text('确认'));
    await tester.pump();

    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, '保存中...'),
    );
    expect(button.onPressed, isNull);

    repository.allowSave();
    await tester.pumpAndSettle();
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

class _DelayedSaveRepository implements PlannerRepository {
  PlannerSnapshot value = PlannerSnapshot.empty();
  final _allowSave = Completer<void>();

  void allowSave() {
    if (!_allowSave.isCompleted) _allowSave.complete();
  }

  @override
  Future<void> clear() async => value = PlannerSnapshot.empty();

  @override
  Future<PlannerSnapshot> load() async => value;

  @override
  Future<void> save(PlannerSnapshot snapshot) async {
    await _allowSave.future;
    value = snapshot;
  }
}
