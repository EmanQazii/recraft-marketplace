import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/config/app_config.dart';

/// Work done while the splash shows, resolving to the route to open next. It always lasts at
/// least [AppConfig.splashMinimum] so the splash animation can finish.
///
/// Today every launch continues to the welcome screen. When sign-in is built (F1), this is
/// where a stored session sends the user straight to home instead.
final startupProvider = FutureProvider<String>((ref) async {
  final config = ref.watch(appConfigProvider);
  await Future<void>.delayed(config.splashMinimum);
  return AppRoutes.welcome;
});
