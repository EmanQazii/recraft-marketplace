import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Build-time settings, passed with --dart-define so no URL or flag is hard-coded:
///
///   flutter run --dart-define=API_BASE_URL=https://api.example.com/api/v1
///
/// The default reaches the backend on the developer machine from the Android emulator.
class AppConfig {
  const AppConfig({
    required this.apiBaseUrl,
    required this.environment,
    this.connectTimeout = const Duration(seconds: 10),
    this.receiveTimeout = const Duration(seconds: 20),
    this.splashMinimum = const Duration(milliseconds: 2200),
  });

  factory AppConfig.fromEnvironment() => const AppConfig(
    apiBaseUrl: String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000/api/v1'),
    environment: String.fromEnvironment('APP_ENV', defaultValue: 'dev'),
  );

  final String apiBaseUrl;

  /// dev | staging | prod
  final String environment;
  final Duration connectTimeout;
  final Duration receiveTimeout;

  /// The splash stays at least this long so its animation can finish.
  final Duration splashMinimum;

  bool get isProduction => environment == 'prod';
}

/// Overridden in tests with a fixed config.
final appConfigProvider = Provider<AppConfig>((ref) => AppConfig.fromEnvironment());
