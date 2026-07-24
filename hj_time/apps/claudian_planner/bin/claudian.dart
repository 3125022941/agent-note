import 'dart:io';

import 'package:claudian_planner/application/cli_runner.dart';
import 'package:claudian_planner/data/planner_factory.dart';

Future<void> main(List<String> arguments) async {
  final controller = await createLocalPlannerController();
  final result = await runCli(
    arguments,
    CliDependencies(
      service: controller.service,
      parser: controller.parser,
      now: controller.now,
      timeZone: controller.timeZone,
    ),
  );
  stdout.writeln(result.stdout);
  exitCode = result.exitCode;
}
