import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/motion/motion.dart';
import '../../features/auth/application/session_controller.dart';
import '../../features/auth/presentation/login_screen.dart';
import '../../features/auth/presentation/sign_up_screen.dart';
import '../../features/home/presentation/home_placeholder_screen.dart';
import '../../features/onboarding/data/onboarding_store.dart';
import '../../features/onboarding/presentation/focus_screen.dart';
import '../../features/onboarding/presentation/interests_screen.dart';
import '../../features/onboarding/presentation/intro_screen.dart';
import '../../features/splash/presentation/splash_screen.dart';
import '../../features/welcome/presentation/welcome_screen.dart';
import 'app_routes.dart';

/// Every screen and how it is shown. Screens navigate by [AppRoutes] only.
///
/// The guard in [_redirect] keeps signed-out users on public screens, keeps signed-in users
/// off them, and sends anyone who has not finished onboarding there before home. It runs
/// again whenever the session changes (sign in, sign out, expired refresh token).
final routerProvider = Provider<GoRouter>((ref) {
  final sessionChanges = ValueNotifier<int>(0);
  ref.listen(sessionProvider, (_, _) => sessionChanges.value++);

  String? redirect(GoRouterState state) {
    final location = state.matchedLocation;
    if (location == AppRoutes.splash) return null;

    final user = ref.read(sessionProvider).value;
    final isPublic = AppRoutes.public.contains(location);
    if (user == null) return isPublic ? null : AppRoutes.welcome;
    if (isPublic) return AppRoutes.home;
    if (location == AppRoutes.home && !ref.read(onboardingStoreProvider).isComplete(user.id)) {
      return AppRoutes.onboarding;
    }
    return null;
  }

  final router = GoRouter(
    initialLocation: AppRoutes.splash,
    refreshListenable: sessionChanges,
    redirect: (context, state) => redirect(state),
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
        pageBuilder: (context, state) => PageTransitions.rise(state, const LoginScreen()),
      ),
      GoRoute(
        path: AppRoutes.register,
        pageBuilder: (context, state) => PageTransitions.rise(state, const SignUpScreen()),
      ),
      GoRoute(
        path: AppRoutes.onboarding,
        pageBuilder: (context, state) => PageTransitions.fade(state, const IntroScreen()),
        routes: [
          GoRoute(
            path: 'interests',
            pageBuilder: (context, state) => PageTransitions.step(state, const InterestsScreen()),
          ),
          GoRoute(
            path: 'focus',
            pageBuilder: (context, state) => PageTransitions.step(state, const FocusScreen()),
          ),
        ],
      ),
      GoRoute(
        path: AppRoutes.home,
        pageBuilder: (context, state) =>
            PageTransitions.fade(state, const HomePlaceholderScreen()),
      ),
    ],
  );

  ref.onDispose(() {
    router.dispose();
    sessionChanges.dispose();
  });
  return router;
});
