import 'dart:convert';

import '../domain/item.dart';
import 'conversation_interpreter.dart';
import 'draft_parser.dart';
import 'model_json_client.dart';

class OpenAiConversationInterpreter implements ConversationInterpreter {
  const OpenAiConversationInterpreter({required this.client});

  final ModelJsonClient client;

  @override
  Future<ConversationInterpretation> interpret({
    required String userText,
    required DateTime now,
    required String timeZone,
  }) async {
    final raw = await client.completeJson(
      instructions: _instructions(now: now, timeZone: timeZone),
      userText: userText,
      schema: _schema,
    );
    final decoded = jsonDecode(raw);
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Model output must be a JSON object.');
    }
    return _interpretDecoded(decoded, now: now, timeZone: timeZone);
  }

  ConversationInterpretation _interpretDecoded(
    Map<String, dynamic> json, {
    required DateTime now,
    required String timeZone,
  }) {
    final kind = _requiredString(json, 'kind');
    final title = _requiredString(json, 'title').trim();
    final needsClarification = json['needsClarification'];
    final assistantText = _requiredString(json, 'assistantText').trim();
    if (needsClarification is! bool) {
      throw const FormatException('needsClarification must be a boolean.');
    }
    if (assistantText.isEmpty) {
      throw const FormatException('assistantText must not be empty.');
    }
    if (needsClarification) {
      final question = (json['question'] as String?)?.trim();
      return ConversationInterpretation(
        assistantText: question?.isNotEmpty == true ? question! : assistantText,
      );
    }

    final type = switch (kind) {
      'calendar' => ItemType.calendar,
      'todo' => ItemType.todo,
      'memo' => ItemType.memo,
      _ => throw FormatException('Unsupported kind: $kind'),
    };
    if (title.isEmpty) {
      throw const FormatException('title must not be empty.');
    }
    final scheduledAt = _parseOptionalDate(json['scheduledAt']);
    if (type == ItemType.calendar && scheduledAt == null) {
      throw const FormatException('calendar items require scheduledAt.');
    }
    final item = PlannerItem(
      id: 'draft-${now.microsecondsSinceEpoch}-${title.hashCode}',
      type: type,
      title: title,
      scheduledAt: scheduledAt,
      duration: null,
      timeZone: scheduledAt == null ? null : timeZone,
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const [],
      createdAt: now,
      updatedAt: now,
      sourceConversationId: null,
    );
    return ConversationInterpretation(
      assistantText: assistantText,
      draft: DraftReady(item),
    );
  }

  String _requiredString(Map<String, dynamic> json, String key) {
    final value = json[key];
    if (value is! String) {
      throw FormatException('$key must be a string.');
    }
    return value;
  }

  DateTime? _parseOptionalDate(Object? value) {
    if (value == null) return null;
    if (value is! String || value.trim().isEmpty) {
      throw const FormatException(
        'scheduledAt must be an ISO date string or null.',
      );
    }
    return DateTime.parse(value);
  }

  String _instructions({required DateTime now, required String timeZone}) =>
      '''
你是 Claudian Planner 的中文计划理解器。当前本地时间：${now.toIso8601String()}，时区：$timeZone。

把用户输入理解为一个待确认草稿，或一个必要追问。只输出符合 JSON Schema 的 JSON，不输出 Markdown。

分类规则：
- calendar：有明确日期和具体小时/分钟的日程或提醒。
- todo：需要完成但没有精确时间的事项；保留“明天下午”等自然时间短语到标题里。
- memo：用户想保存的信息、位置、想法、记录。
- none：无法安全判断且必须追问。

安全规则：
- 不直接承诺已经保存；保存必须由用户点击确认。
- 时间不明确时，不要编造具体小时；可以转成 todo，或在用户明确要求提醒时追问。
- assistantText 要短，中文，适合直接显示给用户。
''';

  static final Map<String, Object?> _schema = {
    'type': 'object',
    'additionalProperties': false,
    'required': [
      'kind',
      'title',
      'scheduledAt',
      'needsClarification',
      'question',
      'assistantText',
    ],
    'properties': {
      'kind': {
        'type': 'string',
        'enum': ['calendar', 'todo', 'memo', 'none'],
      },
      'title': {'type': 'string'},
      'scheduledAt': {
        'type': ['string', 'null'],
        'description':
            'ISO-8601 local datetime when kind is calendar; otherwise null.',
      },
      'needsClarification': {'type': 'boolean'},
      'question': {
        'type': ['string', 'null'],
      },
      'assistantText': {'type': 'string'},
    },
  };
}
