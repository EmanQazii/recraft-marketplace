import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';
import 'api_client.dart';
import 'auth_interceptor.dart';
import 'safe_log_interceptor.dart';
import 'token_storage.dart';

/// Wiring for the network layer. Tests override [tokenStorageProvider] or [apiClientProvider].
final tokenStorageProvider = Provider<TokenStorage>((ref) => SecureTokenStorage());

/// Counts session expiries; the router listens and returns to the welcome screen.
final sessionExpiredProvider = NotifierProvider<SessionExpiredNotifier, int>(
  SessionExpiredNotifier.new,
);

class SessionExpiredNotifier extends Notifier<int> {
  @override
  int build() => 0;

  void signal() => state++;
}

BaseOptions _baseOptions(AppConfig config) => BaseOptions(
  baseUrl: config.apiBaseUrl,
  connectTimeout: config.connectTimeout,
  receiveTimeout: config.receiveTimeout,
  contentType: Headers.jsonContentType,
  responseType: ResponseType.json,
);

final dioProvider = Provider<Dio>((ref) {
  final config = ref.watch(appConfigProvider);
  final dio = Dio(_baseOptions(config));
  dio.interceptors.add(
    AuthInterceptor(
      storage: ref.watch(tokenStorageProvider),
      refreshClient: Dio(_baseOptions(config)),
      retryClient: dio,
      onSessionExpired: () => ref.read(sessionExpiredProvider.notifier).signal(),
    ),
  );
  if (!config.isProduction) {
    // Debug builds only, and with passwords, tokens and phone numbers hidden.
    dio.interceptors.add(SafeLogInterceptor());
  }
  ref.onDispose(dio.close);
  return dio;
});

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient(ref.watch(dioProvider)));
