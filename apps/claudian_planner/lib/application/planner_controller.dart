import 'package:flutter/foundation.dart';

import '../domain/planner_repository.dart';
import 'draft_parser.dart';
import 'planner_service.dart';

class PlannerController extends ChangeNotifier {
  PlannerController({
    required this.service,
    required this.parser,
    required this.now,
    required this.timeZone,
  });

  final PlannerService service;
  final DraftParser parser;
  final DateTime Function() now;
  final String Function() timeZone;

  DraftParseResult? pendingDraft;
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
    final draft = pendingDraft;
    if (draft is! DraftReady) return;
    _snapshot = await service.create(draft.item);
    pendingDraft = null;
    notifyListeners();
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
}
