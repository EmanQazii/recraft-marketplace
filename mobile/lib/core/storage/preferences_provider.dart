import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Small non-secret settings kept on the device (onboarding answers, UI choices). Loaded
/// once in `main()` and provided by override, so reads are synchronous everywhere else.
/// Tokens never go here: they live in `TokenStorage`.
final sharedPreferencesProvider = Provider<SharedPreferences>(
  (ref) => throw UnimplementedError('Override sharedPreferencesProvider in main()'),
);
