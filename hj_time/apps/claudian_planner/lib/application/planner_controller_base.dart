/// Planner controller 抽象基类：API 后端 [ApiPlannerController] 的接口。
library;

import 'package:flutter/foundation.dart';

import '../api/dtos.dart' as api;
import '../domain/item.dart';
import '../domain/planner_repository.dart';
import 'conversation_message.dart';

abstract class PlannerControllerBase extends ChangeNotifier {
  /// 当前计划快照（看板 / 农场页消费）。
  PlannerSnapshot get snapshot;

  /// 对话消息列表（兼容旧对话页渲染）。
  List<ConversationMessage> get messages;

  /// 是否正在发送/流式处理中。
  bool get isSendingMessage;

  /// 最近一次导入/错误提示文本。
  String? get lastImportMessage;

  /// 当前时间函数（看板页用它计算分区）。
  DateTime Function() get now;

  /// 当前时区函数。
  String Function() get timeZone;

  Future<void> refresh();
  Future<void> submitMessage(String message);
  Future<void> complete(String id);
  Future<void> undoLast();
  Future<void> importCalendar();

  // ---- 周视图 ----

  List<PlannerItem> get weekItems => const [];
  Future<void> refreshWeek() async {}

  // ---- 月视图 ----

  List<PlannerItem> get monthItems => const [];
  List<api.HeatmapPointDto> get heatmap => const [];
  Map<String, List<PlannerItem>> get monthDayItems => const {};
  DateTime? get selectedMonthDay => null;
  Future<void> refreshMonth() async {}
  Future<void> loadDayItems(DateTime date) async {}

  // ---- 看板视图模式 ----

  int get boardViewMode => 0;
  set boardViewMode(int v) {}

  // ---- 主动消息 ----

  int get unreadProactiveCount => 0;
  List<ConversationMessage> get proactiveMessages => const [];
  void startProactivePolling() {}
  void pauseProactivePolling() {}
  void resumeProactivePolling() {}
  Future<void> loadDailyConversation() async {}
  void markProactiveRead() {}
}
