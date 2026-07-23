import 'conversation_interpreter.dart';

class FallbackConversationInterpreter implements ConversationInterpreter {
  const FallbackConversationInterpreter({
    required this.primary,
    required this.fallback,
  });

  final ConversationInterpreter primary;
  final ConversationInterpreter fallback;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async {
    try {
      return await primary.interpret(
        userText: userText,
        now: now,
        timeZone: timeZone,
      );
    } catch (_) {
      return fallback.interpret(
        userText: userText,
        now: now,
        timeZone: timeZone,
      );
    }
  }
}
