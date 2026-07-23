import 'dart:async';
import 'dart:convert';
import 'dart:io';

import '../application/model_json_client.dart';

typedef JsonPost =
    Future<Map<String, dynamic>> Function(
      Uri uri,
      Map<String, String> headers,
      Map<String, Object?> body,
    );

class OpenAiResponsesClient implements ModelJsonClient {
  OpenAiResponsesClient({
    required this.apiKeyProvider,
    required this.model,
    Uri? endpoint,
    JsonPost? postJson,
    this.timeout = const Duration(seconds: 20),
  }) : endpoint = endpoint ?? Uri.parse('https://api.openai.com/v1/responses'),
       _postJson = postJson;

  final Future<String?> Function() apiKeyProvider;
  final String model;
  final Uri endpoint;
  final Duration timeout;
  final JsonPost? _postJson;

  @override
  Future<String> completeJson({
    required String instructions,
    required String userText,
    required Map<String, Object?> schema,
  }) async {
    final key = (await apiKeyProvider())?.trim();
    if (key == null || key.isEmpty) {
      throw StateError('OPENAI_API_KEY is not configured.');
    }

    final body = <String, Object?>{
      'model': model,
      'reasoning': {'effort': 'low'},
      'instructions': instructions,
      'input': [
        {'role': 'user', 'content': userText},
      ],
      'text': {
        'format': {
          'type': 'json_schema',
          'name': 'planner_interpretation',
          'strict': true,
          'schema': schema,
        },
      },
    };
    final headers = <String, String>{
      'Authorization': 'Bearer $key',
      'Content-Type': 'application/json',
    };
    final json = await (_postJson ?? _defaultPostJson)(
      endpoint,
      headers,
      body,
    ).timeout(timeout);
    return _extractOutputText(json);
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
          'OpenAI Responses API returned ${response.statusCode}: ${_trimForError(responseBody)}',
          uri: uri,
        );
      }
      final decoded = jsonDecode(responseBody);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('OpenAI response must be a JSON object.');
      }
      return decoded;
    } finally {
      client.close(force: true);
    }
  }

  String _extractOutputText(Map<String, dynamic> json) {
    final direct = json['output_text'];
    if (direct is String && direct.trim().isNotEmpty) return direct;

    final output = json['output'];
    if (output is List) {
      final parts = <String>[];
      for (final item in output) {
        if (item is! Map) continue;
        final content = item['content'];
        if (content is! List) continue;
        for (final contentItem in content) {
          if (contentItem is! Map) continue;
          if (contentItem['type'] == 'output_text') {
            final text = contentItem['text'];
            if (text is String && text.isNotEmpty) parts.add(text);
          }
        }
      }
      if (parts.isNotEmpty) return parts.join('\n');
    }

    throw const FormatException('OpenAI response did not contain output text.');
  }

  String _trimForError(String value) =>
      value.length <= 500 ? value : '${value.substring(0, 500)}...';
}
