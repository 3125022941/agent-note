import 'package:flutter/material.dart';

import 'application/planner_controller.dart';
import 'data/planner_factory.dart';
import 'presentation/planner_shell.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final controller = await createPlannerController();
  runApp(ClaudianPlannerApp(controller: controller));
}

class ClaudianPlannerApp extends StatelessWidget {
  const ClaudianPlannerApp({super.key, this.controller});
  final PlannerController? controller;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Claudian Planner',
    theme: ThemeData(colorSchemeSeed: Colors.green, useMaterial3: true),
    home: controller == null
        ? const Scaffold(body: Center(child: Text('Today')))
        : PlannerShell(controller: controller!),
  );
}
