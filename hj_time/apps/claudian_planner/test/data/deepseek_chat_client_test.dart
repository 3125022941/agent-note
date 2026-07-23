import 'package:claudian_planner/data/deepseek_chat_client.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('uses flash model by default and accepts environment override', () {
    expect(DeepSeekChatClient.modelFromEnvironment({}), 'deepseek-v4-flash');
    expect(
      DeepSeekChatClient.modelFromEnvironment({
        'DEEPSEEK_MODEL': '  deepseek-v4-pro  ',
      }),
      'deepseek-v4-pro',
    );
  });

  test('posts a DeepSeek JSON chat completion request', () async {
    Uri? postedUri;
    Map<String, String>? postedHeaders;
    Map<String, Object?>? postedBody;
    final client = DeepSeekChatClient(
      apiKeyProvider: () async => 'test-key',
      model: 'deepseek-v4-flash',
      endpoint: Uri.parse('https://example.test/chat/completions'),
      postJson: (uri, headers, body) async {
        postedUri = uri;
        postedHeaders = headers;
        postedBody = body;
        return {
          'choices': [
            {
              'message': {'content': '{"kind":"todo"}'},
            },
          ],
        };
      },
    );

    final result = await client.completeJson(
      instructions: '只输出 json',
      userText: '买菜',
      schema: {'type': 'object'},
    );

    expect(result, '{"kind":"todo"}');
    expect(postedUri, Uri.parse('https://example.test/chat/completions'));
    expect(postedHeaders?['Authorization'], 'Bearer test-key');
    expect(postedHeaders?['Content-Type'], 'application/json');
    expect(postedBody?['model'], 'deepseek-v4-flash');
    expect(postedBody?['response_format'], {'type': 'json_object'});
    expect(postedBody?['max_tokens'], 800);
    expect(postedBody?['stream'], isFalse);
    expect(postedBody?['thinking'], {'type': 'disabled'});
    final messages = postedBody?['messages'] as List<Object?>;
    expect(messages.first, isA<Map<String, Object?>>());
    expect((messages.first as Map<String, Object?>)['role'], 'system');
    expect(
      (messages.first as Map<String, Object?>)['content'],
      contains('json'),
    );
    expect(
      (messages.first as Map<String, Object?>)['content'],
      contains('"type":"object"'),
    );
    expect(messages.last, {'role': 'user', 'content': '买菜'});
  });

  test('throws without posting when api key is missing', () async {
    var posted = false;
    final client = DeepSeekChatClient(
      apiKeyProvider: () async => ' ',
      model: 'deepseek-v4-flash',
      postJson: (_, _, _) async {
        posted = true;
        return {};
      },
    );

    await expectLater(
      () => client.completeJson(
        instructions: '只输出 json',
        userText: '买菜',
        schema: {'type': 'object'},
      ),
      throwsA(isA<StateError>()),
    );
    expect(posted, isFalse);
  });

  test('throws format exception when no assistant content exists', () async {
    final client = DeepSeekChatClient(
      apiKeyProvider: () async => 'test-key',
      model: 'deepseek-v4-flash',
      postJson: (_, _, _) async => {'choices': []},
    );

    await expectLater(
      () => client.completeJson(
        instructions: '只输出 json',
        userText: '买菜',
        schema: {'type': 'object'},
      ),
      throwsA(isA<FormatException>()),
    );
  });
}
