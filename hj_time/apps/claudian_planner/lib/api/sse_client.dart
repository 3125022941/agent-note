/// SSE client：把 POST /chat 的 text/event-stream 解析为 AgentEvent 流。
library;

import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'dtos.dart';

/// SSE 事件解析器：把 HTTP 字节流解析为 AgentEvent。
///
/// 后端协议（每个事件）：
///   event: <type>
///   data: <json>
///   <空行>
class SseAgentStream {
  SseAgentStream(this._stream);

  final Stream<List<int>> _stream;

  /// 把字节流转为 AgentEvent 流。
  Stream<AgentEvent> parse() async* {
    final buffer = <int>[];
    await for (final chunk in _stream) {
      buffer.addAll(chunk);
      // 按双换行（事件分隔）切分
      while (_hasCompleteEvent(buffer)) {
        final rawEvent = _extractEvent(buffer);
        final event = _parseEvent(rawEvent);
        if (event != null) yield event;
      }
    }
    // 处理残留
    if (buffer.isNotEmpty) {
      final event = _parseEvent(utf8.decode(buffer));
      if (event != null) yield event;
    }
  }

  static bool _hasCompleteEvent(List<int> buf) {
    // 查找 \n\n 分隔
    for (var i = 1; i < buf.length; i++) {
      if (buf[i - 1] == 10 && buf[i] == 10) return true;
    }
    return false;
  }

  static List<int> _extractEvent(List<int> buf) {
    for (var i = 1; i < buf.length; i++) {
      if (buf[i - 1] == 10 && buf[i] == 10) {
        final event = buf.sublist(0, i);
        // 移除事件 + 分隔的两个 \n
        buf.removeRange(0, i + 1);
        return event;
      }
    }
    final event = List<int>.from(buf);
    buf.clear();
    return event;
  }

  static AgentEvent? _parseEvent(String raw) {
    var eventType = '';
    var dataLine = '';
    for (final line in raw.split('\n')) {
      if (line.startsWith('event:')) {
        eventType = line.substring(6).trim();
      } else if (line.startsWith('data:')) {
        dataLine = line.substring(5).trim();
      }
    }
    if (eventType.isEmpty) return null;

    Map<String, dynamic> _data() {
      if (dataLine.isEmpty) return {};
      try {
        final d = jsonDecode(dataLine);
        return d is Map<String, dynamic> ? d : <String, dynamic>{};
      } catch (_) {
        return {};
      }
    }

    return switch (eventType) {
      'thinking' => ThinkingEvent(_data()['text'] as String? ?? ''),
      'tool_call' => ToolCallEvent(
          _data()['tool'] as String? ?? '',
          Map<String, dynamic>.from(_data()['args'] as Map? ?? const {})),
      'tool_result' => ToolResultEvent(
          _data()['tool'] as String? ?? '',
          Map<String, dynamic>.from(_data()['result'] as Map? ?? const {})),
      'message' => MessageEvent(_data()['text'] as String? ?? ''),
      'done' => DoneEvent(_data()['conversation_id'] as String? ?? ''),
      'error' => ErrorEvent(_data()['message'] as String? ?? '未知错误'),
      _ => null,
    };
  }
}

/// 发起 SSE POST 请求，返回 AgentEvent 流。
///
/// 用 http.Client 发送，通过 response.stream 拿字节流解析。
/// 注意：http 包的 streamedRequest 需要手动管理。
Future<Stream<AgentEvent>> postChatStream(
  Uri url,
  String message, {
  String? conversationId,
  String timeZone = 'Asia/Shanghai',
  Map<String, String>? headers,
}) async {
  final client = http.Client();
  final body = jsonEncode({
    'message': message,
    if (conversationId != null) 'conversation_id': conversationId,
    'time_zone': timeZone,
  });
  final request = http.Request('POST', url)
    ..headers['Content-Type'] = 'application/json'
    ..headers['Accept'] = 'text/event-stream'
    ..body = body;
  if (headers != null) request.headers.addAll(headers);

  final response = await client.send(request);
  if (response.statusCode != 200) {
    final errorBody = await response.stream.bytesToString();
    client.close();
    throw Exception('SSE 请求失败 ${response.statusCode}: $errorBody');
  }

  final stream = SseAgentStream(response.stream).parse();
  // 流结束后自动关闭 client
  return stream.whenComplete(client.close);
}
