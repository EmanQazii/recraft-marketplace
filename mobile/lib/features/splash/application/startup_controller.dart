import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/config/app_config.dart';
import '../../auth/application/session_controller.dart';

/// Work done while the splash shows, resolving to the route to open next. It always lasts at
/// least [AppConfig.splashMinimum] so the splash animation can finish.
///
/// A stored session (checked with `GET /me`) goes home, where the router guard sends users
/// who have not finished onboarding there first. Anything else goes to the welcome screen.
final startupProvider = FutureProvider<String>((ref) async {
  final config = ref.watch(appConfigProvider);
  final results = await Future.wait<Object?>([
    Future<void>.delayed(config.splashMinimum),
    ref.read(sessionProvider.future).then<Object?>((user) => user, onError: (_) => null),
  ]);
  return results[1] == null ? AppRoutes.welcome : AppRoutes.home;
});
