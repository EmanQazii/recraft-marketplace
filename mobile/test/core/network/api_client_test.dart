import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/network/api_client.dart';
import 'package:recraft/core/network/api_exception.dart';
import 'package:recraft/core/network/auth_interceptor.dart';
import 'package:recraft/core/network/token_storage.dart';

/// Answers requests from a handler instead of the network, and records them.
class _FakeBackend implements HttpClientAdapter {
  _FakeBackend(this.handle);

  final (int, Object) Function(RequestOptions request) handle;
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
      jsonEncode(json),
      status,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

Map<String, Object> _error(String code) => {
  'error': {'code': code, 'message': 'msg $code', 'details': null},
};

({
  ApiClient client,
  _FakeBackend backend,
  _FakeBackend refresh,
  MemoryTokenStorage storage,
  List<int> expired,
})
_setUp({
  required (int, Object) Function(RequestOptions) api,
  (int, Object) Function(RequestOptions)? refresh,
}) {
  final storage = MemoryTokenStorage();
  final backend = _FakeBackend(api);
  final refreshBackend = _FakeBackend(refresh ?? (_) => (401, _error('REFRESH_TOKEN_INVALID')));
  final expired = <int>[];
  final dio = Dio(BaseOptions(baseUrl: 'http://api.test'))..httpClientAdapter = backend;
  final refreshDio = Dio(BaseOptions(baseUrl: 'http://api.test'))
    ..httpClientAdapter = refreshBackend;
  dio.interceptors.add(
    AuthInterceptor(
      storage: storage,
      refreshClient: refreshDio,
      retryClient: dio,
      onSessionExpired: () => expired.add(1),
    ),
  );
  return (
    client: ApiClient(dio),
    backend: backend,
    refresh: refreshBackend,
    storage: storage,
    expired: expired,
  );
}

void main() {
  test('decodes a successful response and sends the bearer token', () async {
    final s = _setUp(api: (_) => (200, {'status': 'ok'}));
    await s.storage.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));

    final status = await s.client.get('/health', decode: (json) => (json! as Map)['status']);

    expect(status, 'ok');
    expect(s.backend.requests.single.headers['Authorization'], 'Bearer a1');
  });

  test('public calls carry no token', () async {
    final s = _setUp(api: (_) => (200, {}));
    await s.storage.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));

    await s.client.post('/auth/login', body: {}, authenticated: false, decode: (_) {});

    expect(s.backend.requests.single.headers.containsKey('Authorization'), isFalse);
  });

  test('backend errors become ApiException with the backend code', () async {
    final s = _setUp(api: (_) => (404, _error('NOT_FOUND')));

    await expectLater(
      s.client.get('/listings/x', decode: (_) {}),
      throwsA(
        isA<ApiException>()
            .having((e) => e.code, 'code', 'NOT_FOUND')
            .having((e) => e.statusCode, 'status', 404)
            .having((e) => e.message, 'message', 'msg NOT_FOUND'),
      ),
    );
  });

  test('an expired token is refreshed once and the request replayed', () async {
    final s = _setUp(
      api: (r) => r.headers['Authorization'] == 'Bearer a2'
          ? (200, {'id': 1})
          : (401, _error('TOKEN_EXPIRED')),
      refresh: (r) => (200, {'access_token': 'a2', 'refresh_token': 'r2', 'expires_in': 900}),
    );
    await s.storage.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));

    final id = await s.client.get('/me', decode: (json) => (json! as Map)['id']);

    expect(id, 1);
    expect(s.refresh.requests.single.data, {'refresh_token': 'r1'});
    expect((await s.storage.read())!.refreshToken, 'r2');
    expect(s.expired, isEmpty);
  });

  test('a failed refresh clears the session and reports it', () async {
    final s = _setUp(api: (_) => (401, _error('TOKEN_EXPIRED')));
    await s.storage.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));

    await expectLater(
      s.client.get('/me', decode: (_) {}),
      throwsA(isA<ApiException>().having((e) => e.code, 'code', 'TOKEN_EXPIRED')),
    );
    expect(await s.storage.read(), isNull);
    expect(s.expired, [1]);
  });

  test('other 401s are not refreshed', () async {
    final s = _setUp(api: (_) => (401, _error('TOKEN_INVALID')));
    await s.storage.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));

    await expectLater(s.client.get('/me', decode: (_) {}), throwsA(isA<ApiException>()));
    expect(s.refresh.requests, isEmpty);
  });
}
