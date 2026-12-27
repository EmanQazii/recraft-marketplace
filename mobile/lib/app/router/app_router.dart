import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/motion/motion.dart';
import '../../features/account/domain/capabilities.dart';
import '../../features/account/presentation/profile_settings_screen.dart';
import '../../features/account/presentation/studio_screen.dart';
import '../../features/apply/presentation/application_screen.dart';
import '../../features/apply/presentation/application_status_screen.dart';
import '../../features/apply/presentation/application_submitted_screen.dart';
import '../../features/apply/presentation/provider_location_screen.dart';
import '../../features/auth/application/session_controller.dart';
import '../../features/auth/presentation/login_screen.dart';
import '../../features/auth/presentation/sign_up_screen.dart';
import '../../features/chat/presentation/chat_inbox_screen.dart';
import '../../features/chat/presentation/conversation_screen.dart';
import '../../features/explore/presentation/craftsman_profile_screen.dart';
import '../../features/explore/presentation/explore_screen.dart';
import '../../features/explore/presentation/listing_detail_screen.dart';
import '../../features/explore/presentation/product_detail_screen.dart';
import '../../features/explore/presentation/results_screen.dart';
import '../../features/explore/presentation/widgets/explore_navigation.dart';
import '../../features/insights/domain/insights.dart';
import '../../features/insights/presentation/insights_screen.dart';
import '../../features/notifications/presentation/activity_screen.dart';
import '../../features/notifications/presentation/notifications_screen.dart';
import '../../features/onboarding/data/onboarding_store.dart';
import '../../features/onboarding/presentation/focus_screen.dart';
import '../../features/onboarding/presentation/interests_screen.dart';
import '../../features/onboarding/presentation/intro_screen.dart';
import '../../features/plan/presentation/craftsman_discovery_screen.dart';
import '../../features/plan/presentation/material_matching_screen.dart';
import '../../features/plan/presentation/material_selection_screen.dart';
import '../../features/plan/presentation/next_step_screen.dart';
import '../../features/plan/presentation/plan_home_screen.dart';
import '../../features/plan/presentation/project_browse_screen.dart';
import '../../features/plan/presentation/project_detail_screen.dart';
import '../../features/plan/presentation/project_request_screen.dart';
import '../../features/plan/presentation/quote_comparison_screen.dart';
import '../../features/purchasing/application/orders_providers.dart';
import '../../features/purchasing/presentation/my_orders_screen.dart';
import '../../features/purchasing/presentation/order_detail_screen.dart';
import '../../features/purchasing/presentation/purchase_request_screen.dart';
import '../../features/purchasing/presentation/request_submitted_screen.dart';
import '../../features/purchasing/presentation/selected_items_screen.dart';
import '../../features/reviews/presentation/to_review_screen.dart';
import '../../features/saved/presentation/saved_items_screen.dart';
import '../../features/seller/presentation/listing_form_screen.dart';
import '../../features/seller/presentation/my_listings_screen.dart';
import '../../features/seller/presentation/seller_request_detail_screen.dart';
import '../../features/seller/presentation/seller_requests_screen.dart';
import '../../features/seller/presentation/seller_workspace_screen.dart';
import '../../features/shell/domain/app_tab.dart';
import '../../features/shell/presentation/app_shell.dart';
import '../../features/splash/presentation/splash_screen.dart';
import '../../features/welcome/presentation/welcome_screen.dart';
import '../../features/workshop/presentation/job_detail_screen.dart';
import '../../features/workshop/presentation/jobs_screen.dart';
import '../../features/workshop/presentation/portfolio_screen.dart';
import '../../features/workshop/presentation/product_form_screen.dart';
import '../../features/workshop/presentation/products_screen.dart';
import '../../features/workshop/presentation/quote_form_screen.dart';
import '../../features/workshop/presentation/services_screen.dart';
import '../../features/workshop/presentation/workshop_request_detail_screen.dart';
import '../../features/workshop/presentation/workshop_requests_screen.dart';
import '../../features/workshop/presentation/workshop_screen.dart';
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
    AppTab.plan => const PlanHomeScreen(),
    AppTab.activity => const ActivityScreen(),
    AppTab.chat => const ChatInboxScreen(),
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
        path: AppRoutes.toReview,
        pageBuilder: (context, state) => PageTransitions.rise(state, const ToReviewScreen()),
      ),
      GoRoute(
        path: AppRoutes.orderPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, OrderDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.projects,
        pageBuilder: (context, state) => PageTransitions.rise(
          state,
          ProjectBrowseScreen(focusSearch: state.extra as bool? ?? false),
        ),
      ),
      GoRoute(
        path: AppRoutes.projectPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ProjectDetailScreen(slug: state.pathParameters['slug']!)),
      ),
      // The planning flow: flat routes, as the screens share state (planFlowProvider)
      // rather than a parent page.
      GoRoute(
        path: AppRoutes.materialMatching,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const MaterialMatchingScreen()),
      ),
      GoRoute(
        path: AppRoutes.nextStep,
        pageBuilder: (context, state) => PageTransitions.step(state, const NextStepScreen()),
      ),
      GoRoute(
        path: AppRoutes.materialSelection,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const MaterialSelectionScreen()),
      ),
      GoRoute(
        path: AppRoutes.craftsmanDiscovery,
        pageBuilder: (context, state) => PageTransitions.step(
          state,
          CraftsmanDiscoveryScreen(returning: state.extra as bool? ?? false),
        ),
      ),
      GoRoute(
        path: AppRoutes.projectRequest,
        pageBuilder: (context, state) => PageTransitions.step(state, const ProjectRequestScreen()),
      ),
      GoRoute(
        path: AppRoutes.quoteRequestPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, QuoteComparisonScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.seller,
        pageBuilder: (context, state) => PageTransitions.rise(state, const SellerWorkspaceScreen()),
      ),
      GoRoute(
        path: AppRoutes.sellerListings,
        pageBuilder: (context, state) => PageTransitions.step(state, const MyListingsScreen()),
      ),
      GoRoute(
        path: AppRoutes.newListing,
        pageBuilder: (context, state) => PageTransitions.rise(state, const ListingFormScreen()),
      ),
      GoRoute(
        path: AppRoutes.editListingPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ListingFormScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.sellerRequests,
        pageBuilder: (context, state) => PageTransitions.step(state, const SellerRequestsScreen()),
      ),
      GoRoute(
        path: AppRoutes.sellerRequestPattern,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, SellerRequestDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.sellerInsights,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const InsightsScreen(role: InsightsRole.seller)),
      ),
      GoRoute(
        path: AppRoutes.workshopInsights,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const InsightsScreen(role: InsightsRole.craftsman)),
      ),
      GoRoute(
        path: AppRoutes.workshop,
        pageBuilder: (context, state) => PageTransitions.rise(state, const WorkshopScreen()),
      ),
      GoRoute(
        path: AppRoutes.workshopRequests,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const WorkshopRequestsScreen()),
      ),
      GoRoute(
        path: AppRoutes.workshopRequestPattern,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, WorkshopRequestDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.quoteFormPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, QuoteFormScreen(requestId: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.workshopJobs,
        pageBuilder: (context, state) => PageTransitions.step(state, const JobsScreen()),
      ),
      GoRoute(
        path: AppRoutes.workshopJobPattern,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, JobDetailScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.workshopServices,
        pageBuilder: (context, state) => PageTransitions.step(state, const ServicesScreen()),
      ),
      GoRoute(
        path: AppRoutes.workshopPortfolio,
        pageBuilder: (context, state) => PageTransitions.step(state, const PortfolioScreen()),
      ),
      GoRoute(
        path: AppRoutes.workshopProducts,
        pageBuilder: (context, state) => PageTransitions.step(state, const ProductsScreen()),
      ),
      GoRoute(
        path: AppRoutes.newProduct,
        pageBuilder: (context, state) => PageTransitions.rise(state, const ProductFormScreen()),
      ),
      GoRoute(
        path: AppRoutes.editProductPattern,
        pageBuilder: (context, state) =>
            PageTransitions.rise(state, ProductFormScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.apply,
        pageBuilder: (context, state) => PageTransitions.rise(
          state,
          ApplicationScreen(
            preselect: ProfileKind.values
                .where((k) => k.name == state.uri.queryParameters['role'])
                .firstOrNull,
          ),
        ),
      ),
      GoRoute(
        path: AppRoutes.applicationSubmitted,
        pageBuilder: (context, state) =>
            PageTransitions.fade(state, const ApplicationSubmittedScreen()),
      ),
      GoRoute(
        path: AppRoutes.applications,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, const ApplicationStatusScreen()),
      ),
      GoRoute(
        path: AppRoutes.notifications,
        pageBuilder: (context, state) => PageTransitions.step(state, const NotificationsScreen()),
      ),
      GoRoute(
        path: AppRoutes.saved,
        pageBuilder: (context, state) => PageTransitions.step(state, const SavedItemsScreen()),
      ),
      GoRoute(
        path: AppRoutes.conversationPattern,
        pageBuilder: (context, state) =>
            PageTransitions.step(state, ConversationScreen(id: _id(state))),
      ),
      GoRoute(
        path: AppRoutes.account,
        pageBuilder: (context, state) => PageTransitions.step(state, const ProfileSettingsScreen()),
      ),
      GoRoute(
        path: AppRoutes.providerLocationPattern,
        pageBuilder: (context, state) => PageTransitions.step(
          state,
          ProviderLocationScreen(
            kind: state.pathParameters['kind'] == ProfileKind.craftsman.name
                ? ProfileKind.craftsman
                : ProfileKind.seller,
          ),
        ),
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
