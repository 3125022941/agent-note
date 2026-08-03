/// DTO 对齐 Python 后端 Pydantic schema (app/schemas/api.py)。
library;

import 'dart:convert';

/// 计划项类型
enum ItemType { calendar, todo, memo }

/// 计划项状态
enum ItemStatus { open, completed }

/// 计划项来源
enum ItemSource { user, externalCalendar, agent }

ItemType itemTypeFromString(String v) => switch (v) {
      'calendar' => ItemType.calendar,
      'todo' => ItemType.todo,
      'memo' => ItemType.memo,
      _ => ItemType.todo,
    };

ItemStatus itemStatusFromString(String v) => switch (v) {
      'open' => ItemStatus.open,
      'completed' => ItemStatus.completed,
      _ => ItemStatus.open,
    };

ItemSource itemSourceFromString(String v) => switch (v) {
      'user' => ItemSource.user,
      'external_calendar' => ItemSource.externalCalendar,
      'agent' => ItemSource.agent,
      _ => ItemSource.user,
    };

/// 计划项 DTO（对应 Python ItemOut）
class ItemDto {
  const ItemDto({
    required this.id,
    required this.type,
    required this.title,
    required this.status,
    required this.source,
    required this.tags,
    required this.createdAt,
    required this.updatedAt,
    required this.isReadOnly,
    this.scheduledAt,
    this.durationMinutes,
    this.timeZone,
    this.priority,
    this.recurrence,
    this.sourceConversationId,
    this.externalSourceId,
    this.externalEventId,
    this.lastImportedAt,
    this.externalRemovedAt,
    this.remindedAt,
    this.completedAt,
  });

  final String id;
  final ItemType type;
  final String title;
  final ItemStatus status;
  final ItemSource source;
  final List<String> tags;
  final DateTime createdAt;
  final DateTime updatedAt;
  final bool isReadOnly;
  final DateTime? scheduledAt;
  final int? durationMinutes;
  final String? timeZone;
  final int? priority;
  final String? recurrence;
  final String? sourceConversationId;
  final String? externalSourceId;
  final String? externalEventId;
  final DateTime? lastImportedAt;
  final DateTime? externalRemovedAt;
  final DateTime? remindedAt;
  final DateTime? completedAt;

  factory ItemDto.fromJson(Map<String, dynamic> json) => ItemDto(
        id: json['id'] as String,
        type: itemTypeFromString(json['type'] as String),
        title: json['title'] as String,
        status: itemStatusFromString(json['status'] as String),
        source: itemSourceFromString(json['source'] as String),
        tags: List<String>.from(json['tags'] as List? ?? const []),
        createdAt: DateTime.parse(json['created_at'] as String),
        updatedAt: DateTime.parse(json['updated_at'] as String),
        isReadOnly: json['is_read_only'] as bool? ?? false,
        scheduledAt: _parseDate(json['scheduled_at']),
        durationMinutes: json['duration_minutes'] as int?,
        timeZone: json['time_zone'] as String?,
        priority: json['priority'] as int?,
        recurrence: json['recurrence'] as String?,
        sourceConversationId: json['source_conversation_id'] as String?,
        externalSourceId: json['external_source_id'] as String?,
        externalEventId: json['external_event_id'] as String?,
        lastImportedAt: _parseDate(json['last_imported_at']),
        externalRemovedAt: _parseDate(json['external_removed_at']),
        remindedAt: _parseDate(json['reminded_at']),
        completedAt: _parseDate(json['completed_at']),
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'type': type.name,
        'title': title,
        'status': status.name,
        'source': source.name,
        'tags': tags,
        'created_at': createdAt.toIso8601String(),
        'updated_at': updatedAt.toIso8601String(),
        'is_read_only': isReadOnly,
        if (scheduledAt != null) 'scheduled_at': scheduledAt!.toIso8601String(),
        if (durationMinutes != null) 'duration_minutes': durationMinutes,
        if (timeZone != null) 'time_zone': timeZone,
        if (priority != null) 'priority': priority,
        if (recurrence != null) 'recurrence': recurrence,
        if (sourceConversationId != null)
          'source_conversation_id': sourceConversationId,
        if (externalSourceId != null) 'external_source_id': externalSourceId,
        if (externalEventId != null) 'external_event_id': externalEventId,
        if (lastImportedAt != null) 'last_imported_at': lastImportedAt!.toIso8601String(),
        if (externalRemovedAt != null) 'external_removed_at': externalRemovedAt!.toIso8601String(),
        if (remindedAt != null) 'reminded_at': remindedAt!.toIso8601String(),
        if (completedAt != null) 'completed_at': completedAt!.toIso8601String(),
      };
}

/// 创建计划项请求（对应 Python ItemCreate）
class CreateItemRequest {
  const CreateItemRequest({
    required this.title,
    this.type = ItemType.todo,
    this.scheduledAt,
    this.durationMinutes,
    this.timeZone,
    this.priority,
    this.recurrence,
    this.tags = const [],
    this.source = ItemSource.user,
    this.externalSourceId,
    this.externalEventId,
    this.isReadOnly = false,
  });

  final String title;
  final ItemType type;
  final DateTime? scheduledAt;
  final int? durationMinutes;
  final String? timeZone;
  final int? priority;
  final String? recurrence;
  final List<String> tags;
  final ItemSource source;
  final String? externalSourceId;
  final String? externalEventId;
  final bool isReadOnly;

  Map<String, dynamic> toJson() => {
        'title': title,
        'type': type.name,
        if (scheduledAt != null) 'scheduled_at': scheduledAt!.toIso8601String(),
        if (durationMinutes != null) 'duration_minutes': durationMinutes,
        if (timeZone != null) 'time_zone': timeZone,
        if (priority != null) 'priority': priority,
        if (recurrence != null) 'recurrence': recurrence,
        'tags': tags,
        'source': source.name,
        if (externalSourceId != null) 'external_source_id': externalSourceId,
        if (externalEventId != null) 'external_event_id': externalEventId,
        'is_read_only': isReadOnly,
      };
}

/// 更新计划项请求（对应 Python ItemUpdate，只传需要改的字段）
class UpdateItemRequest {
  const UpdateItemRequest({
    this.title,
    this.type,
    this.scheduledAt,
    this.durationMinutes,
    this.timeZone,
    this.priority,
    this.recurrence,
    this.status,
    this.tags,
    this.isReadOnly,
  });

  final String? title;
  final ItemType? type;
  final DateTime? scheduledAt;
  final int? durationMinutes;
  final String? timeZone;
  final int? priority;
  final String? recurrence;
  final ItemStatus? status;
  final List<String>? tags;
  final bool? isReadOnly;

  Map<String, dynamic> toJson() => {
        if (title != null) 'title': title,
        if (type != null) 'type': type!.name,
        if (scheduledAt != null) 'scheduled_at': scheduledAt!.toIso8601String(),
        if (durationMinutes != null) 'duration_minutes': durationMinutes,
        if (timeZone != null) 'time_zone': timeZone,
        if (priority != null) 'priority': priority,
        if (recurrence != null) 'recurrence': recurrence,
        if (status != null) 'status': status!.name,
        if (tags != null) 'tags': tags,
        if (isReadOnly != null) 'is_read_only': isReadOnly,
      };
}

/// 农场状态 DTO（对应 Python FarmOut）
class FarmStateDto {
  const FarmStateDto({
    required this.nutrients,
    required this.growthStage,
    required this.isVisible,
  });

  final int nutrients;
  final int growthStage;
  final bool isVisible;

  factory FarmStateDto.fromJson(Map<String, dynamic> json) => FarmStateDto(
        nutrients: json['nutrients'] as int,
        growthStage: json['growth_stage'] as int,
        isVisible: json['is_visible'] as bool,
      );
}

/// 对话 DTO（对应 Python ConversationOut）
class ConversationDto {
  const ConversationDto({
    required this.id,
    required this.createdAt,
    required this.updatedAt,
    this.title,
  });

  final String id;
  final String? title;
  final DateTime createdAt;
  final DateTime updatedAt;

  factory ConversationDto.fromJson(Map<String, dynamic> json) => ConversationDto(
        id: json['id'] as String,
        title: json['title'] as String?,
        createdAt: DateTime.parse(json['created_at'] as String),
        updatedAt: DateTime.parse(json['updated_at'] as String),
      );
}

/// 对话消息 DTO（对应 Python ConversationMessageOut）
class ConversationMessageDto {
  const ConversationMessageDto({
    required this.id,
    required this.role,
    required this.content,
    required this.createdAt,
    this.toolEvents,
  });

  final String id;
  final String role; // user / assistant
  final String content;
  final DateTime createdAt;
  final String? toolEvents; // JSON 字符串

  factory ConversationMessageDto.fromJson(Map<String, dynamic> json) =>
      ConversationMessageDto(
        id: json['id'] as String,
        role: json['role'] as String,
        content: json['content'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
        toolEvents: json['tool_events'] as String?,
      );

  /// 解析 tool_events JSON 为事件列表
  List<Map<String, dynamic>> get parsedToolEvents {
    if (toolEvents == null || toolEvents!.isEmpty) return const [];
    try {
      final decoded = jsonDecode(toolEvents!);
      if (decoded is List) {
        return decoded.cast<Map<String, dynamic>>();
      }
    } catch (_) {}
    return const [];
  }
}

/// SSE Agent 事件（sealed class）
sealed class AgentEvent {
  const AgentEvent();
}

class ThinkingEvent extends AgentEvent {
  const ThinkingEvent(this.text);
  final String text;
}

class ToolCallEvent extends AgentEvent {
  const ToolCallEvent(this.tool, this.args);
  final String tool;
  final Map<String, dynamic> args;
}

class ToolResultEvent extends AgentEvent {
  const ToolResultEvent(this.tool, this.result);
  final String tool;
  final Map<String, dynamic> result;
}

class MessageEvent extends AgentEvent {
  const MessageEvent(this.text);
  final String text;
}

class DoneEvent extends AgentEvent {
  const DoneEvent(this.conversationId);
  final String conversationId;
}

class ErrorEvent extends AgentEvent {
  const ErrorEvent(this.message);
  final String message;
}

DateTime? _parseDate(Object? value) =>
    value == null ? null : DateTime.parse(value as String);

/// 热力图单日数据点（对应 Python HeatmapPoint）
class HeatmapPointDto {
  const HeatmapPointDto({
    required this.date,
    required this.completed,
    required this.scheduled,
  });

  final String date; // YYYY-MM-DD
  final int completed;
  final int scheduled;

  factory HeatmapPointDto.fromJson(Map<String, dynamic> json) => HeatmapPointDto(
        date: json['date'] as String,
        completed: json['completed'] as int,
        scheduled: json['scheduled'] as int,
      );
}

/// 主动消息未读计数（对应 Python UnreadResult）
class UnreadResultDto {
  const UnreadResultDto({
    required this.count,
    this.latestMessageId,
    this.latestMessage,
  });

  final int count;
  final String? latestMessageId;
  final ConversationMessageDto? latestMessage;

  factory UnreadResultDto.fromJson(Map<String, dynamic> json) => UnreadResultDto(
        count: json['count'] as int,
        latestMessageId: json['latest_message_id'] as String?,
        latestMessage: json['latest_message'] == null
            ? null
            : ConversationMessageDto.fromJson(
                json['latest_message'] as Map<String, dynamic>),
      );
}
