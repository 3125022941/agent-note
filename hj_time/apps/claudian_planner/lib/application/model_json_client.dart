abstract interface class ModelJsonClient {
  Future<String> completeJson({
    required String instructions,
    required String userText,
    required Map<String, Object?> schema,
  });
}
