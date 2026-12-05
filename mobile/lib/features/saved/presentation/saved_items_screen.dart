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
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../application/saved_items_provider.dart';
import '../domain/saved_item.dart';
import '../saved_strings.dart';
import 'widgets/saved_card.dart';

/// The tabs in Figma order; craftsmen appear under All.
const _tabTypes = <SavedType?>[null, SavedType.listing, SavedType.product, SavedType.template];

/// Figma "Saved Items": what the user hearted, by kind, with a way to open or remove each.
class SavedItemsScreen extends ConsumerStatefulWidget {
  const SavedItemsScreen({super.key});

  @override
  ConsumerState<SavedItemsScreen> createState() => _SavedItemsScreenState();
}

class _SavedItemsScreenState extends ConsumerState<SavedItemsScreen> {
  int _tab = 0;
  final _removing = <String>{};

  SavedType? get _type => _tabTypes[_tab];

  String? _routeOf(SavedItem item) {
    if (!item.exists) return null;
    return switch (item.type) {
      SavedType.listing => AppRoutes.listing(item.id),
      SavedType.product => AppRoutes.product(item.id),
      SavedType.craftsman => AppRoutes.craftsman(item.id),
      SavedType.template => item.slug == null ? null : AppRoutes.project(item.slug!),
    };
  }

  Future<void> _remove(SavedItem item) async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _removing.add(item.key));
    try {
      await ref.read(savedItemsProvider(_type).notifier).remove(item);
      // The other tabs reload when next shown.
      for (final type in _tabTypes) {
        if (type != _type) ref.invalidate(savedItemsProvider(type));
      }
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(const SnackBar(content: Text(SavedStrings.removed)));
    } on Object catch (error) {
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(error is ApiException ? error.message : '$error')));
    } finally {
      if (mounted) setState(() => _removing.remove(item.key));
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = savedItemsProvider(_type);
    final saved = ref.watch(provider);
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.md,
      AppSpacing.pageGutter,
      22,
    );
    return Scaffold(
      appBar: const AppHeaderBar(title: SavedStrings.title),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 9, AppSpacing.pageGutter, 0),
            child: SegmentedTabs(
              labels: SavedStrings.tabs,
              selected: _tab,
              onChanged: (i) => setState(() => _tab = i),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: context.palette.primary,
              onRefresh: () => ref.refresh(provider.future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(
                  key: ValueKey((_tab, saved is AsyncData)),
                  child: switch (saved) {
                    AsyncData(:final value) when value.items.isEmpty => ListView(
                      children: [
                        const SizedBox(height: AppSpacing.xxl),
                        EmptyState(
                          icon: Icons.favorite_border_rounded,
                          title: SavedStrings.emptyTitle,
                          message: SavedStrings.emptyBody,
                          action: AppButton.secondary(
                            label: SavedStrings.explore,
                            expand: false,
                            onPressed: () => context.go(AppRoutes.explore),
                          ),
                        ),
                      ],
                    ),
                    AsyncData(:final value) => NotificationListener<ScrollNotification>(
                      onNotification: (scroll) {
                        if (scroll.metrics.extentAfter < 400) {
                          ref.read(provider.notifier).loadMore();
                        }
                        return false;
                      },
                      child: ListView.separated(
                        padding: padding,
                        physics: const AlwaysScrollableScrollPhysics(),
                        itemCount: value.items.length,
                        separatorBuilder: (_, _) => const SizedBox(height: 13),
                        itemBuilder: (context, i) {
                          final item = value.items[i];
                          final route = _routeOf(item);
                          return Entrance(
                            key: ValueKey(item.key),
                            delay: AppMotion.staggered(i.clamp(0, 8)),
                            child: SavedCard(
                              item: item,
                              removing: _removing.contains(item.key),
                              onView: route == null ? null : () => context.push(route),
                              onRemove: () => _remove(item),
                            ),
                          );
                        },
                      ),
                    ),
                    AsyncError(:final error) => ListView(
                      children: [
                        const SizedBox(height: AppSpacing.xxl),
                        EmptyState(
                          icon: Icons.cloud_off_outlined,
                          title: SavedStrings.loadFailed,
                          message: error is ApiException ? error.message : '',
                          action: AppButton.secondary(
                            label: SavedStrings.retry,
                            expand: false,
                            onPressed: () => ref.invalidate(provider),
                          ),
                        ),
                      ],
                    ),
                    _ => ListView.separated(
                      padding: padding,
                      physics: const NeverScrollableScrollPhysics(),
                      itemCount: 3,
                      separatorBuilder: (_, _) => const SizedBox(height: 13),
                      itemBuilder: (_, _) => const Skeleton(height: 158, radius: 15),
                    ),
                  },
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
