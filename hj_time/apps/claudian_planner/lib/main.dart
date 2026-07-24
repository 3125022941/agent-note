import 'package:flutter/material.dart';

import 'application/planner_controller_base.dart';
import 'data/planner_factory.dart';
import 'presentation/planner_shell.dart';
import 'presentation/theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final controller = await createPlannerController();
  runApp(ClaudianPlannerApp(controller: controller));
}

class ClaudianPlannerApp extends StatelessWidget {
  const ClaudianPlannerApp({super.key, this.controller});
  final PlannerControllerBase? controller;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Claudian Planner',
    theme: buildClaudianTheme(),
    home: controller == null
        ? const Scaffold(body: Center(child: Text('今日')))
        : PlannerShell(controller: controller!),
  );
}
