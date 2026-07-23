import 'dart:async';
import 'dart:convert';
import 'dart:io';

import '../application/model_json_client.dart';

typedef DeepSeekJsonPost =
    Future<Map<String, dynamic>> Function(
      Uri uri,
      Map<String, String> headers,
      Map<String, Object?> body,
    );

class DeepSeekChatClient implements ModelJsonClient {
  DeepSeekChatClient({
    required this.apiKeyProvider,
    required this.model,
    Uri? endpoint,
    this.postJson,
    this.timeout = const Duration(seconds: 20),
  }) : endpoint =
           endpoint ?? Uri.parse('https://api.deepseek.com/chat/completions');

  final Future<String?> Function() apiKeyProvider;
  final String model;
  final Uri endpoint;
  final DeepSeekJsonPost? postJson;
  final Duration timeout;

  static String modelFromEnvironment(Map<String, String> environment) {
    final configured = environment['DEEPSEEK_MODEL']?.trim();
    return configured == null || configured.isEmpty
        ? 'deepseek-v4-flash'
        : configured;
  }

  @override
  Future<String> completeJson({
    required String instructions,
    required String userText,
    required Map<String, Object?> schema,
  }) async {
    final key = (await apiKeyProvider())?.trim();
    if (key == null || key.isEmpty) {
      throw StateError('DEEPSEEK_API_KEY is not configured.');
    }

    final body = <String, Object?>{
      'model': model,
      'messages': [
        {
          'role': 'system',
          'content': _systemContent(instructions: instructions, schema: schema),
        },
        {'role': 'user', 'content': userText},
      ],
      'response_format': {'type': 'json_object'},
      'thinking': {'type': 'disabled'},
      'stream': false,
      'max_tokens': 800,
    };
    final headers = <String, String>{
      'Authorization': 'Bearer $key',
      'Content-Type': 'application/json',
    };
    final json = await (postJson ?? _defaultPostJson)(
      endpoint,
      headers,
      body,
    ).timeout(timeout);
    return _extractAssistantContent(json);
  }

  String _systemContent({
    required String instructions,
    required Map<String, Object?> schema,
  }) {
    final schemaJson = jsonEncode(schema);
    return '''
$instructions

你必须只输出 json object，不要输出 Markdown。输出必须符合这个 JSON Schema：
$schemaJson

JSON 示例：
{"kind":"todo","title":"买菜","scheduledAt":null,"needsClarification":false,"question":null,"assistantText":"我理解为：待办「买菜」。请确认。"}
''';
  }

  Future<Map<String, dynamic>> _defaultPostJson(
    Uri uri,
    Map<String, String> headers,
    Map<String, Object?> body,
  ) async {
    final client = HttpClient();
    try {
      final request = await client.postUrl(uri).timeout(timeout);
      headers.forEach(request.headers.set);
      request.write(jsonEncode(body));
      final response = await request.close().timeout(timeout);
      final responseBody = await utf8.decoder
          .bind(response)
          .join()
          .timeout(timeout);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw HttpException(
          'DeepSeek API returned ${response.statusCode}: ${_trimForError(responseBody)}',
          uri: uri,
        );
      }
      final decoded = jsonDecode(responseBody);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('DeepSeek response must be a JSON object.');
      }
      return decoded;
    } finally {
      client.close(force: true);
    }
  }

  String _extractAssistantContent(Map<String, dynamic> json) {
    final choices = json['choices'];
    if (choices is! List || choices.isEmpty) {
      throw const FormatException('DeepSeek response did not contain choices.');
    }
    final first = choices.first;
    if (first is! Map) {
      throw const FormatException('DeepSeek choice must be an object.');
    }
    final message = first['message'];
    if (message is! Map) {
      throw const FormatException('DeepSeek choice did not contain a message.');
    }
    final content = message['content'];
    if (content is! String || content.trim().isEmpty) {
      throw const FormatException('DeepSeek message content was empty.');
    }
    return content;
  }

  String _trimForError(String value) =>
      value.length <= 500 ? value : '${value.substring(0, 500)}...';
}
