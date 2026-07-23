import 'package:claudian_planner/application/model_json_client.dart';
import 'package:claudian_planner/application/openai_conversation_interpreter.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('turns model calendar json into a draft and assistant reply', () async {
    final client = FakeModelJsonClient(
      response: '''{
        "kind": "calendar",
        "title": "浇花",
        "scheduledAt": "2026-07-24T15:00:00",
        "needsClarification": false,
        "question": null,
        "assistantText": "我理解为：明天下午 3 点浇花。请确认。"
      }''',
    );
    final interpreter = OpenAiConversationInterpreter(client: client);

    final result = await interpreter.interpret(
      userText: '明天下午我要浇花',
      now: DateTime(2026, 7, 23, 20, 15),
      timeZone: 'Asia/Shanghai',
    );

    expect(result.assistantText, contains('请确认'));
    expect(result.draft, isNotNull);
    final item = result.draft!.item;
    expect(item.type, ItemType.calendar);
    expect(item.title, '浇花');
    expect(item.scheduledAt, DateTime(2026, 7, 24, 15));
    expect(item.timeZone, 'Asia/Shanghai');
    expect(client.lastInstructions, contains('2026-07-23'));
    expect(client.lastInstructions, contains('Asia/Shanghai'));
  });

  test(
    'turns model clarification json into assistant question without draft',
    () async {
      final interpreter = OpenAiConversationInterpreter(
        client: FakeModelJsonClient(
          response: '''{
          "kind": "none",
          "title": "",
          "scheduledAt": null,
          "needsClarification": true,
          "question": "明天下午大概几点？",
          "assistantText": "明天下午大概几点？"
        }''',
        ),
      );

      final result = await interpreter.interpret(
        userText: '提醒我明天下午',
        now: DateTime(2026, 7, 23, 20, 15),
        timeZone: 'Asia/Shanghai',
      );

      expect(result.assistantText, '明天下午大概几点？');
      expect(result.draft, isNull);
    },
  );

  test('throws format exception for invalid model output', () async {
    final interpreter = OpenAiConversationInterpreter(
      client: FakeModelJsonClient(response: '{"kind":"todo"}'),
    );

    expect(
      () => interpreter.interpret(
        userText: '买菜',
        now: DateTime(2026, 7, 23, 20, 15),
        timeZone: 'Asia/Shanghai',
      ),
      throwsA(isA<FormatException>()),
    );
  });
}

class FakeModelJsonClient implements ModelJsonClient {
  FakeModelJsonClient({required this.response});
  final String response;
  String? lastInstructions;

  @override
  Future<String> completeJson({
    required String instructions,
    required String userText,
    required Map<String, Object?> schema,
  }) async {
    lastInstructions = instructions;
    return response;
  }
}
