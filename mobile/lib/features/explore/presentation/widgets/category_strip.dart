import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/selection/category_tile.dart';
import '../../application/explore_providers.dart';
import '../../domain/search_query.dart';
import 'async_parts.dart';
import 'explore_navigation.dart';

/// The horizontal category tiles of an Explore tab. Tapping one opens its results.
class CategoryStrip extends ConsumerWidget {
  const CategoryStrip({super.key, required this.kind});

  final ExploreKind kind;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final AsyncValue<List<(String, String)>> categories = switch (kind) {
      ExploreKind.materials =>
        ref
            .watch(materialCategoriesProvider)
            .whenData((list) => [for (final c in list) (c.slug, c.name)]),
      ExploreKind.products =>
        ref
            .watch(productCategoriesProvider)
            .whenData((list) => [for (final c in list) (c.slug, c.name)]),
      ExploreKind.craftsmen =>
        ref.watch(skillsProvider).whenData((list) => [for (final c in list) (c.slug, c.name)]),
    };

    return switch (categories) {
      AsyncData(:final value) => SizedBox(
        height: 108,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          itemCount: value.length,
          separatorBuilder: (_, _) => const SizedBox(width: 12),
          itemBuilder: (context, i) {
            final (slug, name) = value[i];
            return Entrance(
              delay: AppMotion.staggered(i),
              offset: const Offset(24, 0),
              child: CategoryTile(
                label: name,
                // The four Figma artworks, in turn.
                art: AppAssets.categoryArt[i % AppAssets.categoryArt.length],
                onTap: () => context.openResults(
                  SearchQuery(kind: kind, category: slug),
                  title: name,
                ),
              ),
            );
          },
        ),
      ),
      AsyncError(:final error) => InlineError(
        error: error,
        onRetry: () => ref.invalidate(switch (kind) {
          ExploreKind.materials => materialCategoriesProvider,
          ExploreKind.products => productCategoriesProvider,
          ExploreKind.craftsmen => skillsProvider,
        }),
      ),
      _ => const SkeletonStrip(width: 80, height: 104),
    };
  }
}
