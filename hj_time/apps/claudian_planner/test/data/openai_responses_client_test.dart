import 'package:claudian_planner/data/openai_responses_client.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'posts a structured Responses API request and returns output_text',
    () async {
      Uri? postedUri;
      Map<String, String>? postedHeaders;
      Map<String, Object?>? postedBody;
      final client = OpenAiResponsesClient(
        apiKeyProvider: () async => 'test-key',
        model: 'gpt-5.6-terra',
        endpoint: Uri.parse('https://example.test/v1/responses'),
        postJson: (uri, headers, body) async {
          postedUri = uri;
          postedHeaders = headers;
          postedBody = body;
          return {'output_text': '{"kind":"todo"}'};
        },
      );

      final result = await client.completeJson(
        instructions: '只输出 JSON',
        userText: '买菜',
        schema: {'type': 'object'},
      );

      expect(result, '{"kind":"todo"}');
      expect(postedUri, Uri.parse('https://example.test/v1/responses'));
      expect(postedHeaders?['Authorization'], 'Bearer test-key');
      expect(postedBody?['model'], 'gpt-5.6-terra');
      expect(postedBody?['instructions'], '只输出 JSON');
      expect(postedBody?['input'], [
        {'role': 'user', 'content': '买菜'},
      ]);
      final text = postedBody?['text'] as Map<String, Object?>;
      final format = text['format'] as Map<String, Object?>;
      expect(format['type'], 'json_schema');
      expect(format['strict'], isTrue);
      expect(format['schema'], {'type': 'object'});
    },
  );

  test('extracts text from Responses output array', () async {
    final client = OpenAiResponsesClient(
      apiKeyProvider: () async => 'test-key',
      model: 'gpt-5.6-terra',
      postJson: (_, __, ___) async => {
        'output': [
          {
            'type': 'message',
            'content': [
              {'type': 'output_text', 'text': '{"kind":"memo"}'},
            ],
          },
        ],
      },
    );

    final result = await client.completeJson(
      instructions: '只输出 JSON',
      userText: '记一下护照位置',
      schema: {'type': 'object'},
    );

    expect(result, '{"kind":"memo"}');
  });

  test('throws without posting when api key is missing', () async {
    var posted = false;
    final client = OpenAiResponsesClient(
      apiKeyProvider: () async => '  ',
      model: 'gpt-5.6-terra',
      postJson: (_, __, ___) async {
        posted = true;
        return {'output_text': '{}'};
      },
    );

    await expectLater(
      () => client.completeJson(
        instructions: '只输出 JSON',
        userText: '买菜',
        schema: {'type': 'object'},
      ),
      throwsA(isA<StateError>()),
    );
    expect(posted, isFalse);
  });
}
