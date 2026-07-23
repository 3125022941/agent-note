import 'draft_parser.dart';

enum ConversationRole { user, assistant, system }

class ConversationMessage {
  const ConversationMessage({
    required this.id,
    required this.role,
    required this.text,
    required this.createdAt,
    required this.draft,
  });

  final String id;
  final ConversationRole role;
  final String text;
  final DateTime createdAt;
  final DraftReady? draft;

  bool get isUser => role == ConversationRole.user;
  bool get isAssistant => role == ConversationRole.assistant;
}
