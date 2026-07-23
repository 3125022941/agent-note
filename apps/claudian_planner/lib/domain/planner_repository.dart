import 'farm.dart';
import 'item.dart';
import 'operation.dart';

class PlannerSnapshot {
  final List<PlannerItem> items;
  final FarmState farm;
  final List<OperationRecord> operations;

  const PlannerSnapshot({
    required this.items,
    required this.farm,
    required this.operations,
  });

  factory PlannerSnapshot.empty() => PlannerSnapshot(
    items: const [],
    farm: FarmState.initial(),
    operations: const [],
  );

  PlannerSnapshot copyWith({
    List<PlannerItem>? items,
    FarmState? farm,
    List<OperationRecord>? operations,
  }) => PlannerSnapshot(
    items: items ?? this.items,
    farm: farm ?? this.farm,
    operations: operations ?? this.operations,
  );

  Map<String, dynamic> toJson({bool includeOperations = true}) => {
    'items': items.map((item) => item.toJson()).toList(),
    'farm': farm.toJson(),
    if (includeOperations)
      'operations': operations.map((operation) => operation.toJson()).toList(),
  };

  factory PlannerSnapshot.fromJson(Map<String, dynamic> json) =>
      PlannerSnapshot(
        items: (json['items'] as List<dynamic>? ?? const [])
            .map(
              (item) =>
                  PlannerItem.fromJson(Map<String, dynamic>.from(item as Map)),
            )
            .toList(),
        farm: FarmState.fromJson(
          Map<String, dynamic>.from(json['farm'] as Map? ?? const {}),
        ),
        operations: (json['operations'] as List<dynamic>? ?? const [])
            .map(
              (operation) => OperationRecord.fromJson(
                Map<String, dynamic>.from(operation as Map),
              ),
            )
            .toList(),
      );
}

abstract class PlannerRepository {
  Future<PlannerSnapshot> load();
  Future<void> save(PlannerSnapshot snapshot);
  Future<void> clear();
}
