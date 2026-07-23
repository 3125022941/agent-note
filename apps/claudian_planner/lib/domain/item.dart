enum ItemType { calendar, todo, memo }

enum ItemStatus { open, completed }

class PlannerItem {
  final String id;
  final ItemType type;
  final String title;
  final DateTime? scheduledAt;
  final Duration? duration;
  final String? timeZone;
  final int? priority;
  final String? recurrence;
  final ItemStatus status;
  final List<String> tags;
  final DateTime createdAt;
  final DateTime updatedAt;
  final String? sourceConversationId;
  final String? externalSourceId;
  final String? externalEventId;
  final bool isReadOnly;
  final DateTime? lastImportedAt;
  final DateTime? externalRemovedAt;

  const PlannerItem({
    required this.id,
    required this.type,
    required this.title,
    required this.scheduledAt,
    required this.duration,
    required this.timeZone,
    required this.priority,
    required this.recurrence,
    required this.status,
    required this.tags,
    required this.createdAt,
    required this.updatedAt,
    required this.sourceConversationId,
    this.externalSourceId,
    this.externalEventId,
    this.isReadOnly = false,
    this.lastImportedAt,
    this.externalRemovedAt,
  });

  String? get externalKey => externalSourceId == null || externalEventId == null
      ? null
      : '$externalSourceId:$externalEventId';

  PlannerItem copyWith({
    ItemType? type,
    String? title,
    DateTime? scheduledAt,
    bool clearScheduledAt = false,
    Duration? duration,
    bool clearDuration = false,
    String? timeZone,
    bool clearTimeZone = false,
    int? priority,
    bool clearPriority = false,
    String? recurrence,
    bool clearRecurrence = false,
    ItemStatus? status,
    List<String>? tags,
    DateTime? updatedAt,
    String? sourceConversationId,
    bool clearSourceConversationId = false,
    String? externalSourceId,
    bool clearExternalSourceId = false,
    String? externalEventId,
    bool clearExternalEventId = false,
    bool? isReadOnly,
    DateTime? lastImportedAt,
    bool clearLastImportedAt = false,
    DateTime? externalRemovedAt,
    bool clearExternalRemovedAt = false,
  }) => PlannerItem(
    id: id,
    type: type ?? this.type,
    title: title ?? this.title,
    scheduledAt: clearScheduledAt ? null : scheduledAt ?? this.scheduledAt,
    duration: clearDuration ? null : duration ?? this.duration,
    timeZone: clearTimeZone ? null : timeZone ?? this.timeZone,
    priority: clearPriority ? null : priority ?? this.priority,
    recurrence: clearRecurrence ? null : recurrence ?? this.recurrence,
    status: status ?? this.status,
    tags: tags ?? this.tags,
    createdAt: createdAt,
    updatedAt: updatedAt ?? this.updatedAt,
    sourceConversationId: clearSourceConversationId
        ? null
        : sourceConversationId ?? this.sourceConversationId,
    externalSourceId: clearExternalSourceId
        ? null
        : externalSourceId ?? this.externalSourceId,
    externalEventId: clearExternalEventId
        ? null
        : externalEventId ?? this.externalEventId,
    isReadOnly: isReadOnly ?? this.isReadOnly,
    lastImportedAt: clearLastImportedAt
        ? null
        : lastImportedAt ?? this.lastImportedAt,
    externalRemovedAt: clearExternalRemovedAt
        ? null
        : externalRemovedAt ?? this.externalRemovedAt,
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'type': type.name,
    'title': title,
    'scheduledAt': scheduledAt?.toIso8601String(),
    'durationMinutes': duration?.inMinutes,
    'timeZone': timeZone,
    'priority': priority,
    'recurrence': recurrence,
    'status': status.name,
    'tags': tags,
    'createdAt': createdAt.toIso8601String(),
    'updatedAt': updatedAt.toIso8601String(),
    'sourceConversationId': sourceConversationId,
    'externalSourceId': externalSourceId,
    'externalEventId': externalEventId,
    'isReadOnly': isReadOnly,
    'lastImportedAt': lastImportedAt?.toIso8601String(),
    'externalRemovedAt': externalRemovedAt?.toIso8601String(),
  };

  factory PlannerItem.fromJson(Map<String, dynamic> json) => PlannerItem(
    id: json['id'] as String,
    type: ItemType.values.byName(json['type'] as String),
    title: json['title'] as String,
    scheduledAt: _date(json['scheduledAt']),
    duration: json['durationMinutes'] == null
        ? null
        : Duration(minutes: json['durationMinutes'] as int),
    timeZone: json['timeZone'] as String?,
    priority: json['priority'] as int?,
    recurrence: json['recurrence'] as String?,
    status: ItemStatus.values.byName(json['status'] as String),
    tags: List<String>.from(json['tags'] as List<dynamic>? ?? const []),
    createdAt: DateTime.parse(json['createdAt'] as String),
    updatedAt: DateTime.parse(json['updatedAt'] as String),
    sourceConversationId: json['sourceConversationId'] as String?,
    externalSourceId: json['externalSourceId'] as String?,
    externalEventId: json['externalEventId'] as String?,
    isReadOnly: json['isReadOnly'] as bool? ?? false,
    lastImportedAt: _date(json['lastImportedAt']),
    externalRemovedAt: _date(json['externalRemovedAt']),
  );

  static DateTime? _date(Object? value) =>
      value == null ? null : DateTime.parse(value as String);
}
