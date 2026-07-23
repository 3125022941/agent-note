import 'dart:io';

import 'package:claudian_planner/data/encrypted_file_repository.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:cryptography/cryptography.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late Directory tempDir;
  late SecretKey key;

  setUp(() async {
    tempDir = await Directory.systemTemp.createTemp('claudian-test-');
    key = SecretKey(List<int>.filled(32, 7));
  });

  tearDown(() => tempDir.delete(recursive: true));

  test('round-trips a snapshot without plaintext in the file', () async {
    final repository = EncryptedFileRepository(
      directory: () async => tempDir,
      key: () async => key,
    );
    final item = PlannerItem(
      id: 'item-1',
      type: ItemType.todo,
      title: 'Private dentist appointment',
      scheduledAt: null,
      duration: null,
      timeZone: null,
      priority: null,
      recurrence: null,
      status: ItemStatus.open,
      tags: const [],
      createdAt: DateTime.utc(2026, 7, 23),
      updatedAt: DateTime.utc(2026, 7, 23),
      sourceConversationId: null,
    );

    await repository.save(PlannerSnapshot.empty().copyWith(items: [item]));

    final raw = await File('${tempDir.path}/planner.enc').readAsString();
    expect(raw, isNot(contains(item.title)));
    expect((await repository.load()).items.single.title, item.title);
  });
}
