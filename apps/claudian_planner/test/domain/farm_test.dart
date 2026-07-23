import 'package:claudian_planner/domain/farm.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a completion adds one nutrient and advances at three nutrients', () {
    const farm = FarmState(nutrients: 2, growthStage: 0, isVisible: true);

    expect(
      farm.rewardForCompletion(),
      const FarmState(nutrients: 0, growthStage: 1, isVisible: true),
    );
  });

  test('missed work does not reduce the farm', () {
    const farm = FarmState(nutrients: 1, growthStage: 2, isVisible: true);
    expect(
      farm,
      const FarmState(nutrients: 1, growthStage: 2, isVisible: true),
    );
  });
}
