import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

/// Answers requests from a handler instead of the network, and records them.
class FakeBackend implements HttpClientAdapter {
  FakeBackend(this.handle);

  final (int, Object?) Function(RequestOptions request) handle;
  final requests = <RequestOptions>[];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? body,
    Future<void>? _,
  ) async {
    requests.add(options);
    final (status, json) = handle(options);
    return ResponseBody.fromString(
      json == null ? '' : jsonEncode(json),
      status,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

/// A backend error body as the API sends it.
Map<String, Object?> apiError(String code, [String? message, Object? details]) => {
  'error': {'code': code, 'message': message ?? 'msg $code', 'details': details},
};
