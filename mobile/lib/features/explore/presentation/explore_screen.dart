import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/brand/brand_lockup.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/layout/section_header.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../auth/application/session_controller.dart';
import '../../purchasing/presentation/widgets/cart_button.dart';
import '../../shell/presentation/widgets/notifications_button.dart';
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
    final name = ref.watch(sessionProvider).value?.fullName ?? '';
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        14,
        AppSpacing.pageGutter,
        AppSpacing.md,
      ),
      child: Column(
        children: [
          Row(
            children: [
              const Expanded(
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Entrance.pop(child: BrandLockup()),
                ),
              ),
              const CartButton(),
              const SizedBox(width: AppSpacing.xs),
              const NotificationsButton(),
              const SizedBox(width: AppSpacing.xs),
              Semantics(
                button: true,
                label: 'Profile & Settings',
                child: GestureDetector(
                  onTap: () => context.push(AppRoutes.account),
                  child: InitialsAvatar(name: name, size: 32),
                ),
              ),
            ],
          ),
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
          const SizedBox(height: 10),
          Entrance(
            delay: AppMotion.stagger * 2,
            child: SegmentedTabs(
              labels: [for (final k in ExploreKind.values) k.label],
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
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        heading(ExploreStrings.categoriesTitle(kind)),
        CategoryStrip(kind: kind),
        const SizedBox(height: AppSpacing.md),
        heading(
          ExploreStrings.recentTitle(kind),
          trailing: IdleMotion(
            bob: 0,
            swayDegrees: 4,
            child: SvgPicture.asset(AppAssets.flourish, height: 34),
          ),
        ),
        ResultsCarousel(query: ExploreScreen.recentQuery(kind)),
      ],
    );
  }
}
