import 'package:dio/dio.dart';

import 'token_storage.dart';

/// Adds the bearer token to every request and renews it when it expires.
///
/// On a 401 with `TOKEN_EXPIRED`, it calls `POST /auth/refresh` once, stores the new pair
/// (refresh tokens are single use on the backend) and replays the request. Being a
/// [QueuedInterceptor], requests that fail together wait for that one refresh instead of
/// each spending the refresh token. If the refresh fails, tokens are cleared and
/// [onSessionExpired] runs so the app can return to the welcome screen.
class AuthInterceptor extends QueuedInterceptor {
  AuthInterceptor({
    required TokenStorage storage,
    required Dio refreshClient,
    required Dio retryClient,
    this.onSessionExpired,
  }) : _storage = storage,
       _refreshClient = refreshClient,
       _retryClient = retryClient;

  /// Marks requests that must not carry a token (login, register, refresh).
  static const skipAuth = 'skipAuth';
  static const _retried = 'authRetried';
  static const _refreshPath = '/auth/refresh';

  final TokenStorage _storage;

  /// A client without this interceptor, so refreshing cannot recurse.
  final Dio _refreshClient;

  /// The main client, used to replay the original request.
  final Dio _retryClient;
  final void Function()? onSessionExpired;

  @override
  Future<void> onRequest(RequestOptions options, RequestInterceptorHandler handler) async {
    if (options.extra[skipAuth] != true) {
      final tokens = await _storage.read();
      if (tokens != null) options.headers['Authorization'] = 'Bearer ${tokens.accessToken}';
    }
    handler.next(options);
  }

  @override
  Future<void> onError(DioException err, ErrorInterceptorHandler handler) async {
    final request = err.requestOptions;
    if (!_isExpiredToken(err) ||
        request.extra[skipAuth] == true ||
        request.extra[_retried] == true) {
      return handler.next(err);
    }

    final current = await _storage.read();
    if (current == null) return handler.next(err);

    // Another queued request may have refreshed already: then only replay.
    final sentWith = request.headers['Authorization'];
    final AuthTokens fresh;
    if (sentWith != 'Bearer ${current.accessToken}') {
      fresh = current;
    } else {
      final renewed = await _refresh(current.refreshToken);
      if (renewed == null) {
        await _storage.clear();
        onSessionExpired?.call();
        return handler.next(err);
      }
      fresh = renewed;
    }

    try {
      request
        ..headers['Authorization'] = 'Bearer ${fresh.accessToken}'
        ..extra[_retried] = true;
      handler.resolve(await _retryClient.fetch<dynamic>(request));
    } on DioException catch (retryError) {
      handler.next(retryError);
    }
  }

  Future<AuthTokens?> _refresh(String refreshToken) async {
    try {
      final response = await _refreshClient.post<Map<String, dynamic>>(
        _refreshPath,
        data: {'refresh_token': refreshToken},
      );
      final tokens = AuthTokens.fromJson(response.data!);
      await _storage.write(tokens);
      return tokens;
    } on DioException {
      return null;
    }
  }

  static bool _isExpiredToken(DioException err) {
    if (err.response?.statusCode != 401) return false;
    final body = err.response?.data;
    final error = body is Map<String, dynamic> ? body['error'] : null;
    return error is Map<String, dynamic> && error['code'] == 'TOKEN_EXPIRED';
  }
}
