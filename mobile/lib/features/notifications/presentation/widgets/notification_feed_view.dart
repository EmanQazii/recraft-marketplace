import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/network/api_exception.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/day_groups.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/empty_state.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../../../core/widgets/layout/day_heading.dart';
import '../../application/notification_feed.dart';
import '../../domain/app_notification.dart';
import '../../notifications_strings.dart';

/// A day-grouped notification feed ("Today", "Yesterday", ...) with pull to refresh,
/// more pages near the end, skeletons while loading and an empty or error state.
class NotificationFeedView extends ConsumerWidget {
  const NotificationFeedView({
    super.key,
    required this.query,
    required this.itemBuilder,
    required this.empty,
    this.header,
  });

  final NotificationQuery query;
  final Widget Function(BuildContext context, AppNotification notification) itemBuilder;

  /// Shown when the feed has nothing.
  final Widget empty;

  /// A row above the feed in every state (e.g. a shortcut to purchase requests).
  final Widget? header;

  static const _padding = EdgeInsets.fromLTRB(
    AppSpacing.pageGutter,
    AppSpacing.md,
    AppSpacing.pageGutter,
    22,
  );

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final provider = notificationFeedProvider(query);
    final feed = ref.watch(provider);
    final top = [?header, if (header != null) const SizedBox(height: 13)];
    return RefreshIndicator(
      color: context.palette.primary,
      onRefresh: () => ref.refresh(provider.future),
      child: switch (feed) {
        AsyncData(:final value) when value.items.isEmpty => ListView(
          padding: _padding,
          children: [
            ...top,
            const SizedBox(height: AppSpacing.lg),
            empty,
          ],
        ),
        AsyncData(:final value) => NotificationListener<ScrollNotification>(
          onNotification: (scroll) {
            if (scroll.metrics.extentAfter < 400) ref.read(provider.notifier).loadMore();
            return false;
          },
          child: _GroupedList(
            padding: _padding,
            top: top,
            groups: groupByDay(value.items, (n) => n.createdAt),
            loadingMore: value.loadingMore,
            itemBuilder: itemBuilder,
          ),
        ),
        AsyncError(:final error) => ListView(
          padding: _padding,
          children: [
            ...top,
            const SizedBox(height: AppSpacing.lg),
            EmptyState(
              icon: Icons.cloud_off_outlined,
              title: NotificationsStrings.loadFailed,
              message: error is ApiException ? error.message : '',
              action: AppButton.secondary(
                label: NotificationsStrings.retry,
                expand: false,
                onPressed: () => ref.invalidate(provider),
              ),
            ),
          ],
        ),
        _ => ListView(
          padding: _padding,
          physics: const NeverScrollableScrollPhysics(),
          children: [
            ...top,
            const Skeleton(height: 26, width: 90, radius: 8),
            for (var i = 0; i < 4; i++) ...[
              const SizedBox(height: 9),
              const Skeleton(height: 92, radius: 15),
            ],
          ],
        ),
      },
    );
  }
}

class _GroupedList extends StatelessWidget {
  const _GroupedList({
    required this.padding,
    required this.top,
    required this.groups,
    required this.loadingMore,
    required this.itemBuilder,
  });

  final EdgeInsets padding;
  final List<Widget> top;
  final List<DayGroup<AppNotification>> groups;
  final bool loadingMore;
  final Widget Function(BuildContext context, AppNotification notification) itemBuilder;

  @override
  Widget build(BuildContext context) {
    // One flat list of rows, so long feeds build lazily.
    final rows = <Widget Function(BuildContext)>[
      for (final widget in top) (_) => widget,
      for (final (g, group) in groups.indexed) ...[
        (_) => Padding(
          padding: EdgeInsets.only(top: g == 0 ? 0 : 13 - 9),
          child: DayHeading(Formats.day(group.day)),
        ),
        for (final n in group.items)
          (context) => Padding(
            padding: const EdgeInsets.only(top: 9),
            child: KeyedSubtree(key: ValueKey(n.id), child: itemBuilder(context, n)),
          ),
      ],
      if (loadingMore)
        (context) => Padding(
          padding: const EdgeInsets.all(AppSpacing.md),
          child: Center(
            child: SizedBox.square(
              dimension: 22,
              child: CircularProgressIndicator(strokeWidth: 2, color: context.palette.primary),
            ),
          ),
        ),
    ];
    return ListView.builder(
      padding: padding,
      physics: const AlwaysScrollableScrollPhysics(),
      itemCount: rows.length,
      itemBuilder: (context, i) => i < 10
          ? Entrance(delay: AppMotion.staggered(i), child: rows[i](context))
          : rows[i](context),
    );
  }
}
