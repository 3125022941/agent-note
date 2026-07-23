import 'package:claudian_planner/application/conversation_message.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('conversation message identifies sender role', () {
    final user = ConversationMessage(
      id: 'message-1',
      role: ConversationRole.user,
      text: '明天下午三点买药',
      createdAt: DateTime.utc(2026, 7, 23, 8),
      draft: null,
    );

    final assistant = ConversationMessage(
      id: 'message-2',
      role: ConversationRole.assistant,
      text: '我理解为：明天下午 3:00 买药。请确认。',
      createdAt: DateTime.utc(2026, 7, 23, 8, 1),
      draft: null,
    );

    expect(user.isUser, isTrue);
    expect(user.isAssistant, isFalse);
    expect(assistant.isUser, isFalse);
    expect(assistant.isAssistant, isTrue);
  });
}
