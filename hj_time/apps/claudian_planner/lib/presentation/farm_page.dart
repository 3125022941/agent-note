import 'package:flutter/material.dart';

import '../application/planner_controller.dart';

class FarmPage extends StatelessWidget {
  const FarmPage({super.key, required this.controller});
  final PlannerController controller;

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) {
      final farm = controller.snapshot.farm;
      return Scaffold(
        appBar: AppBar(title: const Text('我的农场')),
        body: Center(
          child: farm.isVisible
              ? Text(
                  '作物阶段 ${farm.growthStage}\n养分 ${farm.nutrients}/3',
                  textAlign: TextAlign.center,
                )
              : const Text('农场已隐藏'),
        ),
      );
    },
  );
}
