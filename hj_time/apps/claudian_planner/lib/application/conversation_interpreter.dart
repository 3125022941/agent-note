import 'draft_parser.dart';

class ConversationInterpretation {
  const ConversationInterpretation({required this.assistantText, this.draft});

  final String assistantText;
  final DraftReady? draft;
}

abstract class ConversationInterpreter {
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  });
}
