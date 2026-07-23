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

  ConversationMessage copyWith({
    String? id,
    ConversationRole? role,
    String? text,
    DateTime? createdAt,
    DraftReady? draft,
    bool clearDraft = false,
  }) => ConversationMessage(
    id: id ?? this.id,
    role: role ?? this.role,
    text: text ?? this.text,
    createdAt: createdAt ?? this.createdAt,
    draft: clearDraft ? null : draft ?? this.draft,
  );
}
