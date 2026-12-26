import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/buttons/pill_action.dart';
import '../../../core/widgets/cards/stat_tile.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/layout/page_section_heading.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/application/capabilities_provider.dart';
import '../../explore/explore_strings.dart';
import '../../insights/insights_strings.dart';
import '../../purchasing/domain/order.dart';
import '../application/seller_providers.dart';
import '../domain/seller_listing.dart';
import '../domain/seller_order.dart';
import '../seller_strings.dart';
import 'widgets/listing_cards.dart';
import 'widgets/request_card.dart';

/// Figma "ReCraft · Seller Workspace" (183:1825): counts from `GET /me/stats`, quick
/// actions, the newest listings and the newest purchase requests. Products are a craftsman's
/// in the backend, so "Add Product" lives in the Craftsman Workspace instead.
class SellerWorkspaceScreen extends ConsumerWidget {
  const SellerWorkspaceScreen({super.key});

  Future<void> _refresh(WidgetRef ref) async {
    ref
      ..refreshListings()
      ..refreshRequests();
    await ref.read(sellerStatsProvider.future);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final stats = ref.watch(sellerStatsProvider).value;
    final active = ref.watch(capabilitiesProvider).value?.seller.active ?? true;
    final listings = ref.watch(sellerListingsProvider(ListingFilter.all));
    final requests = ref.watch(sellerRequestsProvider(RequestFilter.all));

    final sections = <Widget>[
      if (!active)
        Padding(
          padding: const EdgeInsets.only(top: AppSpacing.md),
          child: SurfaceCard(
            child: Text(
              SellerStrings.suspended,
              style: context.type.note.copyWith(color: palette.textStrong),
            ),
          ),
        ),
      const PageSectionHeading(SellerStrings.overview),
      Row(
        children: [
          Expanded(
            child: StatTile(
              count: stats?.activeListings,
              label: SellerStrings.activeListings,
              icon: Icons.inventory_2_outlined,
              onTap: () => context.push(AppRoutes.sellerListings),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: StatTile(
              count: stats?.pendingRequests,
              label: SellerStrings.pendingRequests,
              icon: Icons.storefront_outlined,
              onTap: () => context.push(AppRoutes.sellerRequests),
            ),
          ),
        ],
      ),
      const PageSectionHeading(SellerStrings.quickActions),
      Row(
        children: [
          Expanded(
            child: PillAction(
              icon: Icons.add_rounded,
              label: SellerStrings.addMaterial,
              onTap: active ? () => context.push(AppRoutes.newListing) : null,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: PillAction(
              icon: Icons.receipt_long_outlined,
              label: SellerStrings.viewRequests,
              onTap: () => context.push(AppRoutes.sellerRequests),
            ),
          ),
        ],
      ),
      const SizedBox(height: 10),
      PillAction(
        icon: Icons.insights_outlined,
        label: InsightsStrings.open,
        onTap: () => context.push(AppRoutes.sellerInsights),
      ),
      PageSectionHeading(
        SellerStrings.myListings,
        action: SellerStrings.manageAll,
        onAction: () => context.push(AppRoutes.sellerListings),
      ),
      ..._listings(context, ref, listings),
      PageSectionHeading(
        SellerStrings.recentRequests,
        action: SellerStrings.viewAllRequests,
        onAction: () => context.push(AppRoutes.sellerRequests),
      ),
      ..._requests(context, requests),
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: SellerStrings.workspaceTitle),
      body: RefreshIndicator(
        color: palette.primary,
        backgroundColor: palette.field,
        onRefresh: () => _refresh(ref),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          children: [
            for (final (i, s) in sections.indexed)
              i < 10 ? Entrance(delay: AppMotion.staggered(i), child: s) : s,
          ],
        ),
      ),
    );
  }

  List<Widget> _listings(
    BuildContext context,
    WidgetRef ref,
    AsyncValue<List<SellerListing>> listings,
  ) => switch (listings) {
    AsyncData(:final value) when value.isEmpty => [
      const _Empty(
        icon: Icons.inventory_2_outlined,
        title: SellerStrings.noListingsTitle,
        message: SellerStrings.noListingsBody,
      ),
    ],
    AsyncData(:final value) => [
      for (final l in value.take(3))
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: SellerListingRow(
            listing: l,
            onTap: () => context.push(
              l.can('edit') ? AppRoutes.editListing(l.id) : AppRoutes.sellerListings,
            ),
          ),
        ),
    ],
    AsyncError(:final error) => [
      _Failed(error: error, onRetry: () => ref.invalidate(sellerListingsProvider)),
    ],
    _ => [
      for (var i = 0; i < 3; i++)
        const Padding(
          padding: EdgeInsets.only(bottom: 10),
          child: Skeleton(height: 78, radius: 15),
        ),
    ],
  };

  List<Widget> _requests(BuildContext context, AsyncValue<List<Order>> requests) =>
      switch (requests) {
        AsyncData(:final value) when value.isEmpty => [
          const _Empty(
            icon: Icons.receipt_long_outlined,
            title: SellerStrings.noRequestsTitle,
            message: SellerStrings.noRequestsBody,
          ),
        ],
        AsyncData(:final value) => [
          for (final o in value.take(3))
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: SellerRequestCard(
                order: o,
                onTap: () => context.push(AppRoutes.sellerRequest(o.id)),
              ),
            ),
        ],
        AsyncError() => const [],
        _ => [const Skeleton(height: 118, radius: 16)],
      };
}

class _Empty extends StatelessWidget {
  const _Empty({required this.icon, required this.title, required this.message});

  final IconData icon;
  final String title;
  final String message;

  @override
  Widget build(BuildContext context) => SurfaceCard(
    child: EmptyState(icon: icon, title: title, message: message),
  );
}

class _Failed extends StatelessWidget {
  const _Failed({required this.error, required this.onRetry});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => SurfaceCard(
    child: EmptyState(
      icon: Icons.cloud_off_outlined,
      title: ExploreStrings.loadFailed,
      message: error is ApiException ? (error as ApiException).message : '',
      action: AppButton.secondary(label: ExploreStrings.retry, expand: false, onPressed: onRetry),
    ),
  );
}
