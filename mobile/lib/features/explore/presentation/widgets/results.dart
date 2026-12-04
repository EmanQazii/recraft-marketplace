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
import 'listing_tile.dart';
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

/// The card for any result.
Widget resultCard(BuildContext context, Object item, {bool carousel = false}) => switch (item) {
  final Listing l => ListingTile(
    listing: l,
    carousel: carousel,
    onTap: () => context.openListing(l.id),
  ),
  final Product p => ProductCard(
    product: p,
    hero: !carousel,
    onTap: () => context.openProduct(p.id),
  ),
  final Craftsman c => CraftsmanCard(
    craftsman: c,
    hero: !carousel,
    onTap: () => context.openCraftsman(c.id),
  ),
  _ => const SizedBox.shrink(),
};

/// A horizontal row of the first results of [query] (Explore home sections).
class ResultsCarousel extends ConsumerWidget {
  const ResultsCarousel({super.key, required this.query});

  final SearchQuery query;

  ({double width, double height}) get _size => switch (query.kind) {
    ExploreKind.materials => (width: 315, height: 126),
    ExploreKind.products => (width: 168, height: 238),
    ExploreKind.craftsmen => (width: 236, height: 196),
  };

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final size = _size;
    return switch (ref.results(query)) {
      AsyncData(:final value) when value.items.isEmpty => const SizedBox.shrink(),
      AsyncData(:final value) => SizedBox(
        height: size.height,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          itemCount: value.items.length.clamp(0, 10),
          separatorBuilder: (_, _) => const SizedBox(width: 12),
          itemBuilder: (context, i) => Entrance(
            delay: AppMotion.staggered(i),
            offset: const Offset(32, 0),
            // Craftsman cards keep their natural height; the others fill the row.
            child: Align(
              alignment: Alignment.topCenter,
              heightFactor: 1,
              child: SizedBox(
                width: size.width,
                height: query.kind == ExploreKind.craftsmen ? null : size.height,
                child: resultCard(context, value.items[i], carousel: true),
              ),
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
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          mainAxisExtent: 238,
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
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          mainAxisExtent: 238,
        ),
        itemCount: 4,
        itemBuilder: (_, _) => const Skeleton(height: 238, radius: 16),
      );
    }
    return SliverList.separated(
      itemCount: 4,
      separatorBuilder: (_, _) => const SizedBox(height: 12),
      itemBuilder: (_, _) => const Skeleton(height: 130, radius: 16),
    );
  }
}
