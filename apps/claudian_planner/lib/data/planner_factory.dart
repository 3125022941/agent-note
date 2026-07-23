import 'dart:convert';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:path_provider/path_provider.dart';

import '../application/draft_parser.dart';
import '../application/planner_controller.dart';
import '../application/planner_service.dart';
import 'encrypted_file_repository.dart';

Future<PlannerController> createPlannerController() async {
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
  final controller = PlannerController(
    service: PlannerService(
      repository: repository,
      now: DateTime.now,
      nextOperationId: () => DateTime.now().microsecondsSinceEpoch.toString(),
    ),
    parser: DraftParser(),
    now: DateTime.now,
    timeZone: () => DateTime.now().timeZoneName,
  );
  await controller.refresh();
  return controller;
}
