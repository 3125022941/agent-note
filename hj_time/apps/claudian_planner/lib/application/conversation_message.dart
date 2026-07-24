enum ConversationRole { user, assistant, system }

class ConversationMessage {
  const ConversationMessage({
    required this.id,
    required this.role,
    required this.text,
    required this.createdAt,
  });

  final String id;
  final ConversationRole role;
  final String text;
  final DateTime createdAt;

  bool get isUser => role == ConversationRole.user;
  bool get isAssistant => role == ConversationRole.assistant;
}
