import 'package:claudian_planner/application/conversation_interpreter.dart';
import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/planner_controller.dart';
import 'package:claudian_planner/application/planner_service.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late MemoryRepository repository;
  late PlannerController controller;
  late DraftReady draft;

  setUp(() {
    repository = MemoryRepository();
    final now = DateTime(2026, 7, 23, 9);
    draft = DraftReady(
      PlannerItem(
        id: 'draft-1',
        type: ItemType.todo,
        title: '买菜',
        scheduledAt: null,
        duration: null,
        timeZone: null,
        priority: null,
        recurrence: null,
        status: ItemStatus.open,
        tags: const [],
        createdAt: now,
        updatedAt: now,
        sourceConversationId: null,
      ),
    );
    controller = PlannerController(
      service: PlannerService(
        repository: repository,
        now: () => now,
        nextOperationId: () => 'op-1',
      ),
      parser: DraftParser(),
      interpreter: FakeInterpreter(
        result: ConversationInterpretation(
          assistantText: '我理解为：待办「买菜」。请确认。',
          draft: draft,
        ),
      ),
      now: () => now,
      timeZone: () => 'Asia/Shanghai',
    );
  });

  test('submit message appends user and assistant messages', () async {
    await controller.submitMessage('买菜');

    expect(controller.messages, hasLength(2));
    expect(controller.messages[0].role, ConversationRole.user);
    expect(controller.messages[0].text, '买菜');
    expect(controller.messages[1].role, ConversationRole.assistant);
    expect(controller.messages[1].text, contains('请确认'));
    expect(controller.pendingDraft, same(draft));
  });

  test('confirm draft appends saved assistant reply', () async {
    await controller.submitMessage('买菜');
    await controller.confirmDraft();

    expect((await repository.load()).items.single.title, '买菜');
    expect(controller.pendingDraft, isNull);
    expect(controller.messages.last.text, '已加入你的计划。');
  });

  test('cancel draft appends cancelled assistant reply', () async {
    await controller.submitMessage('买菜');
    controller.cancelDraft();

    expect(controller.pendingDraft, isNull);
    expect(controller.messages.last.text, '已取消，没有写入计划。');
  });

  test('empty message is ignored', () async {
    await controller.submitMessage('   ');

    expect(controller.messages, isEmpty);
  });
}

class FakeInterpreter implements ConversationInterpreter {
  FakeInterpreter({required this.result});
  final ConversationInterpretation result;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async => result;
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
