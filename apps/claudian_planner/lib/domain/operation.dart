enum OperationKind { create, update, complete, importCalendar }

class OperationRecord {
  final String id;
  final OperationKind kind;
  final DateTime createdAt;
  final Map<String, dynamic> before;
  final Map<String, dynamic> after;

  const OperationRecord({
    required this.id,
    required this.kind,
    required this.createdAt,
    required this.before,
    required this.after,
  });

  Map<String, dynamic> toJson() => {
    'id': id,
    'kind': kind.name,
    'createdAt': createdAt.toIso8601String(),
    'before': before,
    'after': after,
  };

  factory OperationRecord.fromJson(Map<String, dynamic> json) =>
      OperationRecord(
        id: json['id'] as String,
        kind: OperationKind.values.byName(json['kind'] as String),
        createdAt: DateTime.parse(json['createdAt'] as String),
        before: Map<String, dynamic>.from(json['before'] as Map),
        after: Map<String, dynamic>.from(json['after'] as Map),
      );
}
