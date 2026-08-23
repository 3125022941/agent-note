enum ConversationRole { user, assistant, system }

class ConversationMessage {
  const ConversationMessage({
    required this.id,
    required this.role,
    required this.text,
    required this.createdAt,
    this.isProactive = false,
  });

  final String id;
  final ConversationRole role;
  final String text;
  final DateTime createdAt;

  /// 是否为 Agent 主动消息（早间简报/晚间复盘等）。
  /// 用于 UI 区分样式（不同背景色 / 🤖 标识）。
  final bool isProactive;

  bool get isUser => role == ConversationRole.user;
  bool get isAssistant => role == ConversationRole.assistant;

  ConversationMessage copyWith({
    ConversationRole? role,
    String? text,
    DateTime? createdAt,
    bool? isProactive,
  }) =>
      ConversationMessage(
        id: id,
        role: role ?? this.role,
        text: text ?? this.text,
        createdAt: createdAt ?? this.createdAt,
        isProactive: isProactive ?? this.isProactive,
      );
}
