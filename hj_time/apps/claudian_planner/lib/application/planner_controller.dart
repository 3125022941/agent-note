import 'package:flutter/foundation.dart';

import '../calendar/calendar_import_service.dart';
import '../domain/planner_repository.dart';
import 'draft_parser.dart';
import 'planner_service.dart';

class PlannerController extends ChangeNotifier {
  PlannerController({
    required this.service,
    required this.parser,
    required this.now,
    required this.timeZone,
    this.calendarImportService,
  });

  final PlannerService service;
  final DraftParser parser;
  final DateTime Function() now;
  final String Function() timeZone;
  final CalendarImportService? calendarImportService;

  DraftParseResult? pendingDraft;
  String? lastImportMessage;
  bool _isConfirmingDraft = false;
  bool get isConfirmingDraft => _isConfirmingDraft;
  PlannerSnapshot _snapshot = PlannerSnapshot.empty();
  PlannerSnapshot get snapshot => _snapshot;

  Future<void> refresh() async {
    _snapshot = await service.snapshot();
    notifyListeners();
  }

  Future<void> submitMessage(String message) async {
    pendingDraft = parser.parse(message, now(), timeZone());
    notifyListeners();
  }

  Future<void> confirmDraft() async {
    if (_isConfirmingDraft) return;
    final draft = pendingDraft;
    if (draft is! DraftReady) return;
    _isConfirmingDraft = true;
    notifyListeners();
    try {
      _snapshot = await service.create(draft.item);
      pendingDraft = null;
    } on StateError catch (error) {
      if (!error.message.contains('already exists')) rethrow;
      final snapshot = await service.snapshot();
      final alreadyCreated = snapshot.items.any(
        (item) => item.id == draft.item.id,
      );
      if (!alreadyCreated) rethrow;
      _snapshot = snapshot;
      pendingDraft = null;
    } finally {
      _isConfirmingDraft = false;
      notifyListeners();
    }
  }

  void cancelDraft() {
    pendingDraft = null;
    notifyListeners();
  }

  Future<void> complete(String id) async {
    _snapshot = await service.complete(id);
    notifyListeners();
  }

  Future<void> undoLast() async {
    _snapshot = await service.undoLast();
    notifyListeners();
  }

  Future<void> importCalendar() async {
    final importer = calendarImportService;
    if (importer == null) {
      lastImportMessage = '当前平台暂未启用系统日历读取，你仍可手动创建日程。';
      notifyListeners();
      return;
    }
    final current = now();
    final summary = await importer.importRange(
      from: current.subtract(const Duration(days: 7)),
      to: current.add(const Duration(days: 30)),
    );
    if (summary.succeeded) {
      _snapshot = await service.snapshot();
      lastImportMessage =
          '已导入系统日历：新增 ${summary.added} 个，更新 ${summary.updated} 个，外部移除 ${summary.removed} 个。';
    } else {
      lastImportMessage = summary.errorMessage;
    }
    notifyListeners();
  }
}
