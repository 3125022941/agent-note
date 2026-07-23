import 'package:claudian_planner/application/conversation_interpreter.dart';
import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/fallback_conversation_interpreter.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('uses primary interpreter when it succeeds', () async {
    final draft = _draft('primary');
    final interpreter = FallbackConversationInterpreter(
      primary: FakeInterpreter(
        result: ConversationInterpretation(
          assistantText: 'primary ok',
          draft: draft,
        ),
      ),
      fallback: FakeInterpreter(
        result: ConversationInterpretation(assistantText: 'fallback ok'),
      ),
    );

    final result = await interpreter.interpret(
      userText: '买菜',
      now: DateTime(2026, 7, 23),
      timeZone: 'Asia/Shanghai',
    );

    expect(result.assistantText, 'primary ok');
    expect(result.draft, same(draft));
  });

  test('uses fallback interpreter when primary throws', () async {
    final fallbackDraft = _draft('fallback');
    final interpreter = FallbackConversationInterpreter(
      primary: ThrowingInterpreter(),
      fallback: FakeInterpreter(
        result: ConversationInterpretation(
          assistantText: 'fallback ok',
          draft: fallbackDraft,
        ),
      ),
    );

    final result = await interpreter.interpret(
      userText: '买菜',
      now: DateTime(2026, 7, 23),
      timeZone: 'Asia/Shanghai',
    );

    expect(result.assistantText, 'fallback ok');
    expect(result.draft, same(fallbackDraft));
  });
}

DraftReady _draft(String title) => DraftReady(
  PlannerItem(
    id: 'draft-$title',
    type: ItemType.todo,
    title: title,
    scheduledAt: null,
    duration: null,
    timeZone: null,
    priority: null,
    recurrence: null,
    status: ItemStatus.open,
    tags: const [],
    createdAt: DateTime(2026, 7, 23),
    updatedAt: DateTime(2026, 7, 23),
    sourceConversationId: null,
  ),
);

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

class ThrowingInterpreter implements ConversationInterpreter {
  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async => throw StateError('model unavailable');
}
