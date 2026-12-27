import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/empty_state.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../application/explore_providers.dart';
import '../../domain/craftsman.dart';
import '../../domain/material.dart';
import '../../domain/product.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'async_parts.dart';
import 'craftsman_card.dart';
import 'explore_navigation.dart';
import 'material_card.dart';
import 'product_card.dart';

/// Results for a query whatever its kind: watch them, load more, reload.
extension QueryResults on WidgetRef {
  AsyncValue<Paged<Object>> results(SearchQuery query) => switch (query.kind) {
    ExploreKind.materials => watch(listingResultsProvider(query)),
    ExploreKind.products => watch(productResultsProvider(query)),
    ExploreKind.craftsmen => watch(craftsmanResultsProvider(query)),
  };

  void loadMore(SearchQuery query) {
    switch (query.kind) {
      case ExploreKind.materials:
        read(listingResultsProvider(query).notifier).loadMore();
      case ExploreKind.products:
        read(productResultsProvider(query).notifier).loadMore();
      case ExploreKind.craftsmen:
        read(craftsmanResultsProvider(query).notifier).loadMore();
    }
  }

  Future<void> reload(SearchQuery query) async {
    switch (query.kind) {
      case ExploreKind.materials:
        invalidate(listingResultsProvider(query));
        await read(listingResultsProvider(query).future);
      case ExploreKind.products:
        invalidate(productResultsProvider(query));
        await read(productResultsProvider(query).future);
      case ExploreKind.craftsmen:
        invalidate(craftsmanResultsProvider(query));
        await read(craftsmanResultsProvider(query).future);
    }
  }
}

/// Calls [onEnd] when the vertical scroll view inside [child] nears its end.
class LoadMoreListener extends StatelessWidget {
  const LoadMoreListener({super.key, required this.onEnd, required this.child});

  final VoidCallback onEnd;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return NotificationListener<ScrollNotification>(
      onNotification: (n) {
        if (n.metrics.axis == Axis.vertical && n.metrics.extentAfter < 500) onEnd();
        return false;
      },
      child: child,
    );
  }
}

/// The card for any result: each marketplace has its own card. [featured] gives products
/// the wide card of the Explore products band.
Widget resultCard(
  BuildContext context,
  Object item, {
  bool carousel = false,
  bool featured = false,
}) => switch (item) {
  final Listing l => MaterialCard(
    listing: l,
    compact: carousel,
    onTap: () => context.openListing(l.id),
  ),
  final Product p => ProductCard(
    product: p,
    hero: !carousel,
    featured: featured,
    onTap: () => context.openProduct(p.id),
  ),
  final Craftsman c => CraftsmanCard(
    craftsman: c,
    hero: !carousel,
    rail: carousel,
    onTap: () => context.openCraftsman(c.id),
  ),
  _ => const SizedBox.shrink(),
};

/// Size of a carousel card of each marketplace.
({double width, double height}) carouselCardSize(ExploreKind kind) => switch (kind) {
  ExploreKind.materials => (width: 176, height: 226),
  ExploreKind.products => (width: 168, height: 272),
  ExploreKind.craftsmen => (width: 140, height: 182),
};

/// Height of a product in the two-column grid: the photo takes what the text leaves.
const productTileHeight = 272.0;

/// A horizontal row of the first results of [query] (Explore home sections).
class ResultsCarousel extends ConsumerWidget {
  const ResultsCarousel({super.key, required this.query});

  final SearchQuery query;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // The products band shows the wide featured card.
    final featured = query.kind == ExploreKind.products;
    final size = featured ? (width: 248.0, height: 258.0) : carouselCardSize(query.kind);
    return switch (ref.results(query)) {
      AsyncData(:final value) when value.items.isEmpty => const SizedBox.shrink(),
      AsyncData(:final value) => SizedBox(
        height: size.height + 12,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          // Room above for the stacked boards and below for the card shadows.
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 8, AppSpacing.pageGutter, 4),
          itemCount: value.items.length.clamp(0, 10),
          separatorBuilder: (_, _) => const SizedBox(width: 12),
          itemBuilder: (context, i) => Entrance(
            delay: AppMotion.staggered(i),
            offset: const Offset(32, 0),
            child: SizedBox(
              width: size.width,
              child: resultCard(context, value.items[i], carousel: true, featured: featured),
            ),
          ),
        ),
      ),
      AsyncError(:final error) => InlineError(error: error, onRetry: () => ref.reload(query)),
      _ => SkeletonStrip(width: size.width, height: size.height, count: 3),
    };
  }
}

/// Every result of [query] as slivers: a list of materials or craftsmen, a two-column grid
/// of products. Shows skeletons while loading, an empty state, and a spinner while the next
/// page loads. The parent scroll view calls `ref.loadMore(query)` near its end.
class ResultsSliver extends ConsumerWidget {
  const ResultsSliver({super.key, required this.query, this.onClearFilters});

  final SearchQuery query;

  /// Offered in the empty state when filters are on.
  final VoidCallback? onClearFilters;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    const padding = EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter);
    return switch (ref.results(query)) {
      AsyncData(:final value) when value.items.isEmpty => SliverToBoxAdapter(
        child: EmptyState(
          icon: Icons.search_off_rounded,
          title: ExploreStrings.emptyTitle,
          message: ExploreStrings.emptyBody,
          action: onClearFilters == null || query.activeFilters == 0
              ? null
              : AppButton.secondary(
                  label: ExploreStrings.clearFilters,
                  expand: false,
                  onPressed: onClearFilters,
                ),
        ),
      ),
      AsyncData(:final value) => SliverMainAxisGroup(
        slivers: [
          SliverPadding(padding: padding, sliver: _items(context, value.items)),
          if (value.loadingMore)
            const SliverToBoxAdapter(
              child: Padding(
                padding: EdgeInsets.all(AppSpacing.md),
                child: Center(child: CircularProgressIndicator(strokeWidth: 2)),
              ),
            ),
        ],
      ),
      AsyncError(:final error) => SliverToBoxAdapter(
        child: InlineError(error: error, onRetry: () => ref.reload(query)),
      ),
      _ => SliverPadding(padding: padding, sliver: _skeletons()),
    };
  }

  Widget _items(BuildContext context, List<Object> items) {
    // Only the first screenful animates in; later pages appear as they scroll into view.
    Widget animated(int i, Widget child) =>
        i < 8 ? Entrance(delay: AppMotion.staggered(i % 8), child: child) : child;
    if (query.kind == ExploreKind.products) {
      return SliverGrid.builder(
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          mainAxisSpacing: 20,
          crossAxisSpacing: 12,
          mainAxisExtent: productTileHeight,
        ),
        itemCount: items.length,
        itemBuilder: (context, i) => animated(i, resultCard(context, items[i])),
      );
    }
    return SliverList.separated(
      itemCount: items.length,
      separatorBuilder: (_, _) => const SizedBox(height: 12),
      itemBuilder: (context, i) => animated(i, resultCard(context, items[i])),
    );
  }

  Widget _skeletons() {
    if (query.kind == ExploreKind.products) {
      return SliverGrid.builder(
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          mainAxisSpacing: 20,
          crossAxisSpacing: 12,
          mainAxisExtent: productTileHeight,
        ),
        itemCount: 4,
        itemBuilder: (_, _) => const Skeleton(height: productTileHeight, radius: 16),
      );
    }
    return SliverList.separated(
      itemCount: 4,
      separatorBuilder: (_, _) => const SizedBox(height: 12),
      itemBuilder: (_, _) => const Skeleton(height: 150, radius: AppRadii.card),
    );
  }
}
