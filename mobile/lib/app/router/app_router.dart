import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/motion/motion.dart';
import '../../core/network/network_providers.dart';
import '../../features/auth/presentation/auth_placeholder_screen.dart';
import '../../features/splash/presentation/splash_screen.dart';
import '../../features/welcome/presentation/welcome_screen.dart';
import 'app_routes.dart';

/// Every screen and how it is shown. Screens navigate by [AppRoutes] only.
final routerProvider = Provider<GoRouter>((ref) {
  final router = GoRouter(
    initialLocation: AppRoutes.splash,
    routes: [
      GoRoute(
        path: AppRoutes.splash,
        pageBuilder: (context, state) => PageTransitions.fade(state, const SplashScreen()),
      ),
      GoRoute(
        path: AppRoutes.welcome,
        pageBuilder: (context, state) => PageTransitions.fade(state, const WelcomeScreen()),
      ),
      GoRoute(
        path: AppRoutes.login,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, const AuthPlaceholderScreen(title: 'Log in')),
      ),
      GoRoute(
        path: AppRoutes.register,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, const AuthPlaceholderScreen(title: 'Create account')),
      ),
    ],
  );

  // A refresh token that no longer works ends the session: back to the start.
  ref.listen(sessionExpiredProvider, (_, _) => router.go(AppRoutes.welcome));
  ref.onDispose(router.dispose);
  return router;
});
