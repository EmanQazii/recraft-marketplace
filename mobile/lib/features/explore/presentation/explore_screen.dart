import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/layout/section_header.dart';
import '../../../core/widgets/surfaces/marketplace_tags.dart';
import '../../../core/widgets/surfaces/textures.dart';
import '../../shell/presentation/widgets/brand_header_row.dart';
import '../application/explore_providers.dart';
import '../application/explore_tab_provider.dart';
import '../domain/search_query.dart';
import '../explore_strings.dart';
import 'widgets/category_strip.dart';
import 'widgets/explore_navigation.dart';
import 'widgets/results.dart';

/// Figma "ReCraft · Explore Materials / Products / Craftsmen" (nodes 2:5827, 166:438,
/// 166:441): brand header, search, the three tabs, then for the chosen tab its categories,
/// a carousel of recent or recommended items and an endless list of everything.
class ExploreScreen extends ConsumerStatefulWidget {
  const ExploreScreen({super.key});

  /// The carousel and the full list of each tab.
  static SearchQuery recentQuery(ExploreKind kind) => SearchQuery(
    kind: kind,
    sort: kind == ExploreKind.craftsmen ? SortOption.bestMatch : SortOption.newest,
  );

  static SearchQuery allQuery(ExploreKind kind) => SearchQuery(
    kind: kind,
    sort: kind == ExploreKind.materials ? SortOption.bestMatch : SortOption.rating,
  );

  @override
  ConsumerState<ExploreScreen> createState() => _ExploreScreenState();
}

class _ExploreScreenState extends ConsumerState<ExploreScreen> {
  final _scroll = ScrollController();

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final kind = ref.watch(exploreKindProvider);
    final all = ExploreScreen.allQuery(kind);

    // A new tab starts at its top.
    ref.listen(exploreKindProvider, (_, _) {
      if (_scroll.hasClients) {
        _scroll.animateTo(0, duration: AppMotion.medium, curve: AppMotion.emphasized);
      }
    });

    Future<void> refresh() async {
      ref
        ..invalidate(materialCategoriesProvider)
        ..invalidate(productCategoriesProvider)
        ..invalidate(skillsProvider);
      await Future.wait([ref.reload(ExploreScreen.recentQuery(kind)), ref.reload(all)]);
    }

    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: LoadMoreListener(
          onEnd: () => ref.loadMore(all),
          child: RefreshIndicator(
            color: context.palette.primary,
            backgroundColor: context.palette.field,
            onRefresh: refresh,
            child: CustomScrollView(
              controller: _scroll,
              slivers: [
                SliverToBoxAdapter(child: _Header(kind: kind)),
                SliverToBoxAdapter(
                  // A quick cross-fade and lift when switching tabs.
                  child: AnimatedSwitcher(
                    duration: AppMotion.medium,
                    switchInCurve: AppMotion.emphasized,
                    transitionBuilder: (child, animation) => FadeTransition(
                      opacity: animation,
                      child: SlideTransition(
                        position: Tween(
                          begin: const Offset(0, 0.03),
                          end: Offset.zero,
                        ).animate(animation),
                        child: child,
                      ),
                    ),
                    child: _TabSections(key: ValueKey(kind), kind: kind),
                  ),
                ),
                SliverPadding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpacing.pageGutter,
                    AppSpacing.lg,
                    AppSpacing.pageGutter,
                    AppSpacing.xs,
                  ),
                  sliver: SliverToBoxAdapter(
                    child: SectionHeader(title: ExploreStrings.allTitle(kind)),
                  ),
                ),
                ResultsSliver(key: ValueKey('all-$kind'), query: all),
                const SliverToBoxAdapter(child: SizedBox(height: AppSpacing.lg)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Header extends ConsumerWidget {
  const _Header({required this.kind});

  final ExploreKind kind;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        14,
        AppSpacing.pageGutter,
        AppSpacing.md,
      ),
      child: Column(
        children: [
          const BrandHeaderRow(),
          const SizedBox(height: 10),
          Entrance(
            delay: AppMotion.stagger,
            child: SearchField(
              hint: ExploreStrings.searchHint(kind),
              onTap: () =>
                  context.openResults(SearchQuery(kind: kind), title: ExploreStrings.searchTitle),
              onFilter: () => context.openResults(
                SearchQuery(kind: kind),
                title: ExploreStrings.searchTitle,
                openFilters: true,
              ),
            ),
          ),
          const SizedBox(height: 14),
          Entrance(
            delay: AppMotion.stagger * 2,
            child: MarketplaceTags(
              tags: [for (final k in ExploreKind.values) marketplaceTag(context, k)],
              selected: kind.index,
              onChanged: (i) =>
                  ref.read(exploreKindProvider.notifier).select(ExploreKind.values[i]),
            ),
          ),
        ],
      ),
    );
  }
}

class _TabSections extends StatelessWidget {
  const _TabSections({super.key, required this.kind});

  final ExploreKind kind;

  @override
  Widget build(BuildContext context) {
    Widget heading(String title, {Widget? trailing}) => Padding(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        AppSpacing.xs,
        AppSpacing.pageGutter,
        AppSpacing.xs,
      ),
      child: SectionHeader(title: title, trailing: trailing),
    );
    final palette = context.palette;
    final tag = marketplaceTag(context, kind);
    // Each marketplace's "recent" rail sits on a band of its own texture: wood grain for
    // materials, cane for products; craftsmen cards carry their own pegboard strip.
    final band = switch (kind) {
      ExploreKind.materials => (palette.timberTint, SurfaceTexture.grain, palette.timber),
      ExploreKind.products => (palette.accentTint, SurfaceTexture.cane, palette.accent),
      ExploreKind.craftsmen => null,
    };
    final recent = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.pageGutter,
            0,
            AppSpacing.pageGutter,
            AppSpacing.xxs,
          ),
          child: SectionHeader(
            title: ExploreStrings.recentTitle(kind),
            leading: IdleMotion(
              bob: 0,
              swayDegrees: 4,
              child: SvgPicture.asset(tag.art, height: 26, width: 26),
            ),
          ),
        ),
        ResultsCarousel(query: ExploreScreen.recentQuery(kind)),
      ],
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Materials browse by drawing; products and craftsmen by their own chips.
        heading(ExploreStrings.categoriesTitle(kind)),
        CategoryStrip(kind: kind),
        const SizedBox(height: AppSpacing.lg),
        if (band case (final color, final texture, final ink))
          TexturedFill(
            color: color,
            texture: texture,
            ink: ink,
            strength: 0.8,
            child: Padding(padding: const EdgeInsets.only(top: 18, bottom: 12), child: recent),
          )
        else
          recent,
      ],
    );
  }
}

/// The tag of a marketplace in the switcher: its drawing, texture and colours.
MarketplaceTag marketplaceTag(BuildContext context, ExploreKind kind) {
  final palette = context.palette;
  return switch (kind) {
    ExploreKind.materials => MarketplaceTag(
      label: kind.label,
      art: AppAssets.tallOffcut,
      texture: SurfaceTexture.grain,
      color: palette.timber,
      tint: palette.timberTint,
      onTint: palette.onTimberTint,
    ),
    ExploreKind.products => MarketplaceTag(
      label: kind.label,
      art: AppAssets.furniture,
      texture: SurfaceTexture.cane,
      color: palette.accent,
      tint: palette.accentTint,
      onTint: palette.onAccentTint,
    ),
    ExploreKind.craftsmen => MarketplaceTag(
      label: kind.label,
      art: AppAssets.handPlane,
      texture: SurfaceTexture.pegboard,
      color: palette.primaryDeep,
      tint: palette.selection,
      onTint: palette.onSelection,
    ),
  };
}
