import '../domain/item.dart';
import 'conversation_interpreter.dart';
import 'draft_parser.dart';

class LocalRuleInterpreter implements ConversationInterpreter {
  const LocalRuleInterpreter({required this.parser});

  final DraftParser parser;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async {
    final result = parser.parse(userText, now, timeZone);
    return switch (result) {
      DraftReady() => ConversationInterpretation(
        assistantText: _readyText(result.item),
        draft: result,
      ),
      NeedsClarification() => ConversationInterpretation(
        assistantText: result.question,
      ),
    };
  }

  String _readyText(PlannerItem item) {
    final type = switch (item.type) {
      ItemType.calendar => '日程',
      ItemType.todo => '待办',
      ItemType.memo => '备忘',
    };
    final time = item.scheduledAt == null
        ? ''
        : '，时间是 ${item.scheduledAt!.toLocal()} · ${item.timeZone}';
    return '我理解为：$type「${item.title}」$time。请确认。';
  }
}
