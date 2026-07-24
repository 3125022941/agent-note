import 'dart:convert';
import 'dart:io';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:path_provider/path_provider.dart';

import '../api/planner_api_client.dart';
import '../application/api_planner_controller.dart';
import '../application/draft_parser.dart';
import '../application/fallback_conversation_interpreter.dart';
import '../application/local_rule_interpreter.dart';
import '../application/notification_scheduler.dart';
import '../application/openai_conversation_interpreter.dart';
import '../application/planner_controller.dart';
import '../application/planner_controller_base.dart';
import '../application/planner_service.dart';
import 'encrypted_file_repository.dart';
import '../calendar/calendar_import_service.dart';
import 'flutter_notification_gateway.dart';
import 'deepseek_chat_client.dart';
import 'unavailable_calendar_connector.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

/// 后端模式 dart-define：
///   --dart-define=CLAUDIAN_BACKEND=api     启用 Python 后端（REST + SSE）
///   --dart-define=CLAUDIAN_BACKEND=local   （默认）本地 Dart 实现
///   --dart-define=CLAUDIAN_API_BASE_URL=http://localhost:8000
const _kBackend = String.fromEnvironment('CLAUDIAN_BACKEND', defaultValue: 'local');
const _kApiBaseUrl =
    String.fromEnvironment('CLAUDIAN_API_BASE_URL', defaultValue: 'http://localhost:8000');

/// 根据环境变量选择后端实现。main.dart 入口。
Future<PlannerControllerBase> createPlannerController() async {
  if (_kBackend == 'api') {
    return createApiPlannerController(baseUrl: _kApiBaseUrl);
  }
  return createLocalPlannerController();
}

/// 本地 Dart 后端（加密文件存储 + 规则/LLM 解释器）。
Future<PlannerController> createLocalPlannerController() async {
  const storage = FlutterSecureStorage();
  const keyName = 'claudian_planner_aes_key';
  var encoded = await storage.read(key: keyName);
  if (encoded == null) {
    final generated = await AesGcm.with256bits().newSecretKey();
    encoded = base64Encode(await generated.extractBytes());
    await storage.write(key: keyName, value: encoded);
  }
  final repository = EncryptedFileRepository(
    directory: getApplicationDocumentsDirectory,
    key: () async => SecretKey(base64Decode(encoded!)),
  );
  final gateway = FlutterNotificationGateway(FlutterLocalNotificationsPlugin());
  await gateway.initialize();
  final localInterpreter = LocalRuleInterpreter(parser: DraftParser());
  final modelInterpreter = OpenAiConversationInterpreter(
    client: DeepSeekChatClient(
      apiKeyProvider: () async => Platform.environment['DEEPSEEK_API_KEY'],
      model: DeepSeekChatClient.modelFromEnvironment(Platform.environment),
    ),
  );
  final controller = PlannerController(
    service: PlannerService(
      repository: repository,
      now: DateTime.now,
      nextOperationId: () => DateTime.now().microsecondsSinceEpoch.toString(),
      notifications: NotificationScheduler(gateway: gateway, now: DateTime.now),
    ),
    parser: DraftParser(),
    interpreter: FallbackConversationInterpreter(
      primary: modelInterpreter,
      fallback: localInterpreter,
    ),
    now: DateTime.now,
    timeZone: () => DateTime.now().timeZoneName,
    calendarImportService: CalendarImportService(
      repository: repository,
      connector: const UnavailableCalendarConnector(),
      now: DateTime.now,
      nextOperationId: () =>
          'calendar-import-${DateTime.now().microsecondsSinceEpoch}',
    ),
  );
  await controller.refresh();
  return controller;
}

/// Python 后端（REST + LangGraph Agent SSE）。
Future<ApiPlannerController> createApiPlannerController({
  String baseUrl = 'http://localhost:8000',
}) async {
  final controller = ApiPlannerController(
    client: PlannerApiClient(baseUrl: baseUrl),
    now: DateTime.now,
    timeZone: () => DateTime.now().timeZoneName,
  );
  await controller.refresh();
  return controller;
}
