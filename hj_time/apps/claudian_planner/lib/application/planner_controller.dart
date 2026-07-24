import 'package:flutter/foundation.dart';

import '../calendar/calendar_import_service.dart';
import '../domain/planner_repository.dart';
import 'conversation_interpreter.dart';
import 'conversation_message.dart';
import 'draft_parser.dart';
import 'planner_controller_base.dart';
import 'planner_service.dart';

class PlannerController extends PlannerControllerBase {
  PlannerController({
    required this.service,
    required this.parser,
    required this.interpreter,
    required this.now,
    required this.timeZone,
    this.calendarImportService,
  });

  final PlannerService service;
  final DraftParser parser;
  final ConversationInterpreter interpreter;
  final DateTime Function() now;
  final String Function() timeZone;
  final CalendarImportService? calendarImportService;

  DraftParseResult? pendingDraft;
  String? lastImportMessage;
  bool _isConfirmingDraft = false;
  bool get isConfirmingDraft => _isConfirmingDraft;
  bool _isSendingMessage = false;
  bool get isSendingMessage => _isSendingMessage;
  final List<ConversationMessage> _messages = [];
  List<ConversationMessage> get messages => List.unmodifiable(_messages);
  PlannerSnapshot _snapshot = PlannerSnapshot.empty();
  PlannerSnapshot get snapshot => _snapshot;

  Future<void> refresh() async {
    _snapshot = await service.snapshot();
    notifyListeners();
  }

  Future<void> submitMessage(String message) async {
    final text = message.trim();
    if (text.isEmpty || _isSendingMessage) return;
    pendingDraft = null;
    _clearDraftCards();
    _appendMessage(role: ConversationRole.user, text: text);
    _isSendingMessage = true;
    notifyListeners();
    try {
      final interpretation = await interpreter.interpret(
        userText: text,
        now: now(),
        timeZone: timeZone(),
      );
      pendingDraft = interpretation.draft;
      _appendMessage(
        role: ConversationRole.assistant,
        text: interpretation.assistantText,
        draft: interpretation.draft,
      );
    } catch (_) {
      pendingDraft = null;
      _appendMessage(
        role: ConversationRole.assistant,
        text: '我刚才没有处理成功，请换个说法再试一次。',
      );
    } finally {
      _isSendingMessage = false;
      notifyListeners();
    }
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
      _clearDraftCards();
      _appendMessage(role: ConversationRole.assistant, text: '已加入你的计划。');
    } on StateError catch (error) {
      if (!error.message.contains('already exists')) rethrow;
      final snapshot = await service.snapshot();
      final alreadyCreated = snapshot.items.any(
        (item) => item.id == draft.item.id,
      );
      if (!alreadyCreated) rethrow;
      _snapshot = snapshot;
      pendingDraft = null;
      _clearDraftCards();
      _appendMessage(
        role: ConversationRole.assistant,
        text: '这条计划已经存在，我没有重复创建。',
      );
    } finally {
      _isConfirmingDraft = false;
      notifyListeners();
    }
  }

  void cancelDraft() {
    if (pendingDraft == null) return;
    pendingDraft = null;
    _clearDraftCards();
    _appendMessage(role: ConversationRole.assistant, text: '已取消，没有写入计划。');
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

  void _clearDraftCards() {
    for (var index = 0; index < _messages.length; index += 1) {
      if (_messages[index].draft != null) {
        _messages[index] = _messages[index].copyWith(clearDraft: true);
      }
    }
  }

  String _nextMessageId() =>
      'message-${now().microsecondsSinceEpoch}-${_messages.length}';

  void _appendMessage({
    required ConversationRole role,
    required String text,
    DraftReady? draft,
  }) {
    _messages.add(
      ConversationMessage(
        id: _nextMessageId(),
        role: role,
        text: text,
        createdAt: now(),
        draft: draft,
      ),
    );
  }
}
