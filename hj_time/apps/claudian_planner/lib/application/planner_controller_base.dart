/// Planner controller 抽象基类：本地 [PlannerController] 与 API 后端
/// [ApiPlannerController] 的共同接口，便于通过环境变量切换实现。
library;

import 'package:flutter/foundation.dart';

import '../domain/planner_repository.dart';
import 'conversation_message.dart';

abstract class PlannerControllerBase extends ChangeNotifier {
  /// 当前计划快照（看板 / 农场页消费）。
  PlannerSnapshot get snapshot;

  /// 对话消息列表（兼容旧对话页渲染）。
  List<ConversationMessage> get messages;

  /// 是否正在发送/流式处理中。
  bool get isSendingMessage;

  /// 是否正在确认草稿（API 版恒为 false）。
  bool get isConfirmingDraft;

  /// 最近一次导入/错误提示文本。
  String? get lastImportMessage;

  /// 当前时间函数（看板页用它计算分区）。
  DateTime Function() get now;

  /// 当前时区函数。
  String Function() get timeZone;

  Future<void> refresh();
  Future<void> submitMessage(String message);
  Future<void> confirmDraft();
  void cancelDraft();
  Future<void> complete(String id);
  Future<void> undoLast();
  Future<void> importCalendar();
}
