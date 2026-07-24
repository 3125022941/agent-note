import 'dart:async';
import 'dart:convert';

import 'package:claudian_planner/api/dtos.dart';
import 'package:claudian_planner/api/sse_client.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('SseAgentStream', () {
    test('parses a complete event stream into typed AgentEvents', () async {
      final raw = <String>[
        'event: thinking',
        'data: {"text":"分析中"}',
        '',
        'event: tool_call',
        'data: {"tool":"create_item","args":{"title":"买菜"}}',
        '',
        'event: tool_result',
        'data: {"tool":"create_item","result":{"ok":true}}',
        '',
        'event: message',
        'data: {"text":"已创建买菜"}',
        '',
        'event: done',
        'data: {"conversation_id":"conv-1"}',
        '',
      ].join('\n');
      final bytes = Stream<List<int>>.fromIterable([utf8.encode(raw)]);

      final events = await SseAgentStream(bytes).parse().toList();

      expect(events, hasLength(5));
      expect(events[0], isA<ThinkingEvent>());
      expect((events[0] as ThinkingEvent).text, '分析中');
      expect(events[1], isA<ToolCallEvent>());
      expect((events[1] as ToolCallEvent).tool, 'create_item');
      expect((events[1] as ToolCallEvent).args['title'], '买菜');
      expect(events[2], isA<ToolResultEvent>());
      expect((events[2] as ToolResultEvent).result['ok'], true);
      expect(events[3], isA<MessageEvent>());
      expect((events[3] as MessageEvent).text, '已创建买菜');
      expect(events[4], isA<DoneEvent>());
      expect((events[4] as DoneEvent).conversationId, 'conv-1');
    });

    test('parses events delivered across multiple chunks', () async {
      final full = <String>[
        'event: thinking',
        'data: {"text":"a"}',
        '',
        'event: message',
        'data: {"text":"b"}',
        '',
      ].join('\n');
      // 故意切成三个不完整片段
      final mid = full.length ~/ 2;
      final chunks = Stream<List<int>>.fromIterable([
        utf8.encode(full.substring(0, mid)),
        utf8.encode(full.substring(mid, mid + 3)),
        utf8.encode(full.substring(mid + 3)),
      ]);

      final events = await SseAgentStream(chunks).parse().toList();

      expect(events, hasLength(2));
      expect((events[0] as ThinkingEvent).text, 'a');
      expect((events[1] as MessageEvent).text, 'b');
    });

    test('ignores malformed event lines', () async {
      final raw = <String>[
        'event: unknown',
        'data: {}',
        '',
        'event: message',
        'data: {"text":"hi"}',
        '',
      ].join('\n');
      final bytes = Stream<List<int>>.fromIterable([utf8.encode(raw)]);

      final events = await SseAgentStream(bytes).parse().toList();

      expect(events, hasLength(1));
      expect((events.first as MessageEvent).text, 'hi');
    });
  });
}
