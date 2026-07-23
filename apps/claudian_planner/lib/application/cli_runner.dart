import 'dart:io';

import '../calendar/calendar_import_service.dart';
import '../data/ics_calendar_connector.dart';
import 'draft_parser.dart';
import 'planner_service.dart';

class CliDependencies {
  const CliDependencies({
    required this.service,
    required this.parser,
    required this.now,
    required this.timeZone,
  });
  final PlannerService service;
  final DraftParser parser;
  final DateTime Function() now;
  final String Function() timeZone;
}

class CliResult {
  const CliResult(this.exitCode, this.stdout);
  final int exitCode;
  final String stdout;
}

Future<CliResult> runCli(
  List<String> arguments,
  CliDependencies dependencies,
) async {
  if (arguments.isEmpty) {
    return const CliResult(
      2,
      'Usage: claudian <add|list|complete|undo|calendar import --ics <path>>',
    );
  }
  switch (arguments.first) {
    case 'add':
      final confirmed = arguments.skip(1).contains('--confirm');
      final message = arguments
          .skip(1)
          .where((arg) => arg != '--confirm')
          .join(' ');
      if (message.isEmpty) {
        return const CliResult(2, 'Usage: claudian add [--confirm] <message>');
      }
      final draft = dependencies.parser.parse(
        message,
        dependencies.now(),
        dependencies.timeZone(),
      );
      if (draft is NeedsClarification) return CliResult(2, draft.question);
      final item = (draft as DraftReady).item;
      final details =
          '${item.type.name}: ${item.title}\n${item.scheduledAt} · ${item.timeZone}';
      if (!confirmed) return CliResult(0, '$details\nCONFIRM REQUIRED');
      await dependencies.service.create(item);
      return CliResult(0, 'Added\n$details');
    case 'list':
      final items = (await dependencies.service.snapshot()).items;
      return CliResult(
        0,
        items
            .map((item) => '${item.id} ${item.status.name} ${item.title}')
            .join('\n'),
      );
    case 'complete':
      if (arguments.length != 2) {
        return const CliResult(2, 'Usage: claudian complete <id>');
      }
      await dependencies.service.complete(arguments[1]);
      return const CliResult(0, 'Completed');
    case 'undo':
      await dependencies.service.undoLast();
      return const CliResult(0, 'Undone');
    case 'calendar':
      if (arguments.length != 4 ||
          arguments[1] != 'import' ||
          arguments[2] != '--ics') {
        return const CliResult(
          2,
          'Usage: claudian calendar import --ics <path>',
        );
      }
      final importer = CalendarImportService(
        repository: dependencies.service.repository,
        connector: IcsCalendarConnector(file: File(arguments[3])),
        now: dependencies.now,
        nextOperationId: () =>
            'calendar-import-${DateTime.now().microsecondsSinceEpoch}',
      );
      final current = dependencies.now();
      final summary = await importer.importRange(
        from: current.subtract(const Duration(days: 7)),
        to: current.add(const Duration(days: 30)),
      );
      if (!summary.succeeded) {
        return CliResult(1, summary.errorMessage!);
      }
      return CliResult(
        0,
        '已导入系统日历：新增 ${summary.added} 个，更新 ${summary.updated} 个，外部移除 ${summary.removed} 个，跳过 ${summary.skipped} 个。',
      );
    default:
      return const CliResult(
        2,
        'Usage: claudian <add|list|complete|undo|calendar import --ics <path>>',
      );
  }
}
