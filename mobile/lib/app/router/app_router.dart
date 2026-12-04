import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/motion/motion.dart';
import '../../features/account/presentation/profile_settings_screen.dart';
import '../../features/account/presentation/studio_screen.dart';
import '../../features/auth/application/session_controller.dart';
import '../../features/auth/presentation/login_screen.dart';
import '../../features/auth/presentation/sign_up_screen.dart';
import '../../features/explore/presentation/craftsman_profile_screen.dart';
import '../../features/explore/presentation/explore_screen.dart';
import '../../features/explore/presentation/listing_detail_screen.dart';
import '../../features/explore/presentation/product_detail_screen.dart';
import '../../features/explore/presentation/results_screen.dart';
import '../../features/explore/presentation/widgets/explore_navigation.dart';
import '../../features/onboarding/data/onboarding_store.dart';
import '../../features/onboarding/presentation/focus_screen.dart';
import '../../features/onboarding/presentation/interests_screen.dart';
import '../../features/onboarding/presentation/intro_screen.dart';
import '../../features/purchasing/application/orders_providers.dart';
import '../../features/purchasing/presentation/my_orders_screen.dart';
import '../../features/purchasing/presentation/order_detail_screen.dart';
import '../../features/purchasing/presentation/purchase_request_screen.dart';
import '../../features/purchasing/presentation/request_submitted_screen.dart';
import '../../features/purchasing/presentation/selected_items_screen.dart';
import '../../features/shell/domain/app_tab.dart';
import '../../features/shell/presentation/app_shell.dart';
import '../../features/shell/presentation/tab_placeholder_screen.dart';
import '../../features/shell/shell_strings.dart';
import '../../features/splash/presentation/splash_screen.dart';
import '../../features/welcome/presentation/welcome_screen.dart';
import 'app_routes.dart';

/// Every screen and how it is shown. Screens navigate by [AppRoutes] only.
///
/// The guard in `redirect` keeps signed-out users on public screens, keeps signed-in users
/// off them, sends anyone who has not finished onboarding there before the app, and turns
/// [AppRoutes.home] into the user's starting tab. It runs again whenever the session
/// changes (sign in, sign out, expired refresh token).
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

    final onboarding = ref.read(onboardingStoreProvider);
    if (AppRoutes.isInApp(location) && !onboarding.isComplete(user.id)) {
      return AppRoutes.onboarding;
    }
    if (location == AppRoutes.home) {
      return AppTab.startFor(onboarding.read(user.id)?.focus).path;
    }
    return null;
  }

  Widget tabScreen(AppTab tab) => switch (tab) {
    AppTab.explore => const ExploreScreen(),
    AppTab.plan => const TabPlaceholderScreen(
      title: ShellStrings.plan,
      heading: ShellStrings.planSoonTitle,
      message: ShellStrings.planSoonBody,
      icon: Icons.architecture_outlined,
    ),
    AppTab.activity => const TabPlaceholderScreen(
      title: ShellStrings.activity,
      heading: ShellStrings.activitySoonTitle,
      message: ShellStrings.activitySoonBody,
      icon: Icons.receipt_long_outlined,
      actionLabel: ShellStrings.myPurchaseRequests,
      actionRoute: AppRoutes.orders,
    ),
    AppTab.chat => const TabPlaceholderScreen(
      title: ShellStrings.chat,
      heading: ShellStrings.chatSoonTitle,
      message: ShellStrings.chatSoonBody,
      icon: Icons.forum_outlined,
    ),
    AppTab.studio => const StudioScreen(),
  };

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
      // Resolved by the guard above; this is only a fallback.
      GoRoute(path: AppRoutes.home, redirect: (context, state) => AppRoutes.explore),
      StatefulShellRoute(
        builder: (context, state, shell) => shell,
        navigatorContainerBuilder: (context, shell, children) =>
            AppShell(shell: shell, children: children),
        branches: [
          for (final tab in AppTab.values)
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: tab.path,
                  pageBuilder: (context, state) =>
                      NoTransitionPage(key: state.pageKey, child: tabScreen(tab)),
                ),
              ],
            ),
        ],
      ),
      GoRoute(
        path: AppRoutes.search,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ResultsScreen(args: state.extra! as SearchArgs)),
      ),
      GoRoute(
        path: AppRoutes.listingPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ListingDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.productPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ProductDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.craftsmanPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, CraftsmanProfileScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.selectedItems,
        pageBuilder: (context, state) => PageTransitions.rise(state, const SelectedItemsScreen()),
        routes: [
          GoRoute(
            path: 'request',
            pageBuilder: (context, state) =>
                PageTransitions.step(state, const PurchaseRequestScreen()),
          ),
          GoRoute(
            path: 'submitted',
            pageBuilder: (context, state) => PageTransitions.fade(
              state,
              RequestSubmittedScreen(results: state.extra! as List<PlacementResult>),
            ),
          ),
        ],
      ),
      GoRoute(
        path: AppRoutes.orders,
        pageBuilder: (context, state) => PageTransitions.rise(state, const MyOrdersScreen()),
      ),
      GoRoute(
        path: AppRoutes.orderPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, OrderDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.account,
        pageBuilder: (context, state) => PageTransitions.step(state, const ProfileSettingsScreen()),
      ),
    ],
  );

  ref.onDispose(() {
    router.dispose();
    sessionChanges.dispose();
  });
  return router;
});

/// The numeric `:id` of a detail route.
int _id(GoRouterState state) => int.parse(state.pathParameters['id']!);
