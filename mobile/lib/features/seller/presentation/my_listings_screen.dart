import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../account/application/capabilities_provider.dart';
import '../../explore/explore_strings.dart';
import '../application/seller_providers.dart';
import '../domain/seller_listing.dart';
import '../seller_strings.dart';
import 'widgets/listing_cards.dart';
import 'widgets/listing_options.dart';

/// Figma "ReCraft · My Material Listings" (183:1842) from `GET /sellers/me/listings`: the
/// tabs ask the backend for one status; the search narrows what is loaded.
class MyListingsScreen extends ConsumerStatefulWidget {
  const MyListingsScreen({super.key});

  @override
  ConsumerState<MyListingsScreen> createState() => _MyListingsScreenState();
}

class _MyListingsScreenState extends ConsumerState<MyListingsScreen> {
  ListingFilter _filter = ListingFilter.all;
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final listings = ref.watch(sellerListingsProvider(_filter));
    final active = ref.watch(capabilitiesProvider).value?.seller.active ?? true;
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.xs,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );

    final Widget body = switch (listings) {
      AsyncData(:final value) => _list(value, padding),
      AsyncError(:final error) => ListView(
        children: [
          const SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.cloud_off_outlined,
            title: ExploreStrings.loadFailed,
            message: error is ApiException ? error.message : '',
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: () => ref.invalidate(sellerListingsProvider(_filter)),
            ),
          ),
        ],
      ),
      _ => ListView.separated(
        padding: padding,
        itemCount: 3,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (_, _) => const Skeleton(height: 160, radius: 16),
      ),
    };

    return Scaffold(
      appBar: const AppHeaderBar(title: SellerStrings.listingsTitle),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.xs,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            child: Column(
              children: [
                SearchField(
                  hint: SellerStrings.searchHint,
                  onChanged: (v) => setState(() => _query = v),
                ),
                const SizedBox(height: 10),
                SegmentedTabs(
                  labels: SellerStrings.tabs,
                  selected: _filter.index,
                  onChanged: (i) => setState(() => _filter = ListingFilter.values[i]),
                ),
              ],
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => ref.refresh(sellerListingsProvider(_filter).future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(key: ValueKey(_filter), child: body),
              ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: active
          ? BottomActionArea(
              child: AppButton.primary(
                label: SellerStrings.addMaterial,
                onPressed: () => context.push(AppRoutes.newListing),
              ),
            )
          : null,
    );
  }

  Widget _list(List<SellerListing> all, EdgeInsets padding) {
    final q = _query.trim().toLowerCase();
    final shown = q.isEmpty ? all : all.where((l) => l.title.toLowerCase().contains(q)).toList();
    if (shown.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.inventory_2_outlined,
            title: SellerStrings.noMatchesTitle,
            message: SellerStrings.noMatchesBody,
          ),
        ],
      );
    }
    return ListView.separated(
      padding: padding,
      itemCount: shown.length,
      separatorBuilder: (_, _) => const SizedBox(height: 14),
      itemBuilder: (context, i) {
        final l = shown[i];
        return Entrance(
          key: ValueKey(l.id),
          delay: AppMotion.staggered(i.clamp(0, 6)),
          child: SellerListingCard(
            listing: l,
            onEdit: l.can('edit') ? () => context.push(AppRoutes.editListing(l.id)) : null,
            onOptions: listingOptions(l).isEmpty ? null : () => openListingOptions(context, ref, l),
          ),
        );
      },
    );
  }
}
