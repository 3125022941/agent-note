class FarmState {
  final int nutrients;
  final int growthStage;
  final bool isVisible;

  const FarmState({
    required this.nutrients,
    required this.growthStage,
    required this.isVisible,
  });

  factory FarmState.initial() =>
      const FarmState(nutrients: 0, growthStage: 0, isVisible: true);

  FarmState rewardForCompletion() {
    final nextNutrients = nutrients + 1;
    return nextNutrients >= 3
        ? FarmState(
            nutrients: 0,
            growthStage: growthStage + 1,
            isVisible: isVisible,
          )
        : FarmState(
            nutrients: nextNutrients,
            growthStage: growthStage,
            isVisible: isVisible,
          );
  }

  FarmState copyWith({int? nutrients, int? growthStage, bool? isVisible}) =>
      FarmState(
        nutrients: nutrients ?? this.nutrients,
        growthStage: growthStage ?? this.growthStage,
        isVisible: isVisible ?? this.isVisible,
      );

  Map<String, dynamic> toJson() => {
    'nutrients': nutrients,
    'growthStage': growthStage,
    'isVisible': isVisible,
  };

  factory FarmState.fromJson(Map<String, dynamic> json) => FarmState(
    nutrients: json['nutrients'] as int? ?? 0,
    growthStage: json['growthStage'] as int? ?? 0,
    isVisible: json['isVisible'] as bool? ?? true,
  );

  @override
  bool operator ==(Object other) =>
      other is FarmState &&
      other.nutrients == nutrients &&
      other.growthStage == growthStage &&
      other.isVisible == isVisible;

  @override
  int get hashCode => Object.hash(nutrients, growthStage, isVisible);
}
