import 'dart:convert';
import 'dart:io';

import 'package:cryptography/cryptography.dart';

import '../domain/planner_repository.dart';

class EncryptedFileRepository implements PlannerRepository {
  EncryptedFileRepository({
    required this.directory,
    required this.key,
    Cipher? cipher,
  }) : _cipher = cipher ?? AesGcm.with256bits();

  final Future<Directory> Function() directory;
  final Future<SecretKey> Function() key;
  final Cipher _cipher;

  Future<File> get _file async =>
      File('${(await directory()).path}/planner.enc');

  @override
  Future<PlannerSnapshot> load() async {
    final file = await _file;
    if (!await file.exists()) return PlannerSnapshot.empty();

    final document =
        jsonDecode(await file.readAsString()) as Map<String, dynamic>;
    final secretBox = SecretBox(
      base64Decode(document['cipherText'] as String),
      nonce: base64Decode(document['nonce'] as String),
      mac: Mac(base64Decode(document['mac'] as String)),
    );
    final clearText = await _cipher.decrypt(secretBox, secretKey: await key());
    return PlannerSnapshot.fromJson(
      Map<String, dynamic>.from(jsonDecode(utf8.decode(clearText)) as Map),
    );
  }

  @override
  Future<void> save(PlannerSnapshot snapshot) async {
    final clearText = utf8.encode(jsonEncode(snapshot.toJson()));
    final secretBox = await _cipher.encrypt(clearText, secretKey: await key());
    final document = jsonEncode({
      'nonce': base64Encode(secretBox.nonce),
      'cipherText': base64Encode(secretBox.cipherText),
      'mac': base64Encode(secretBox.mac.bytes),
    });
    await (await _file).writeAsString(document, flush: true);
  }

  @override
  Future<void> clear() async {
    final file = await _file;
    if (await file.exists()) await file.delete();
  }
}
