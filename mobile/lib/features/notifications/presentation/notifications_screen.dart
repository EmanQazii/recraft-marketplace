import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../../core/widgets/inputs/filter_dropdown.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../shell/application/badges_provider.dart';
import '../application/notification_feed.dart';
import '../notifications_strings.dart';
import 'open_notification.dart';
import 'widgets/notification_card.dart';
import 'widgets/notification_feed_view.dart';

/// Figma "Notifications": every notification by day with unread dots, Mark All as Read,
/// and the reason when an admin turned something down.
class NotificationsScreen extends ConsumerStatefulWidget {
  const NotificationsScreen({super.key});

  @override
  ConsumerState<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends ConsumerState<NotificationsScreen> {
  bool _unreadOnly = false;

  NotificationQuery get _query => (chip: null, unreadOnly: _unreadOnly);

  Future<void> _markAll() async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      await ref.read(notificationFeedProvider(_query).notifier).markAllRead();
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(const SnackBar(content: Text(NotificationsStrings.markedAllRead)));
    } on Object catch (error) {
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(error is ApiException ? error.message : '$error')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final query = _query;
    final hasUnread = ref.watch(badgesProvider.select((b) => b.notifications > 0));
    return Scaffold(
      appBar: const AppHeaderBar(title: NotificationsStrings.notifications),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 10, AppSpacing.pageGutter, 0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Align(
                  alignment: Alignment.centerRight,
                  child: AnimatedOpacity(
                    opacity: hasUnread ? 1 : 0.45,
                    duration: AppMotion.fast,
                    child: _MarkAllButton(onPressed: hasUnread ? _markAll : null),
                  ),
                ),
                const SizedBox(height: 7),
                FilterDropdown<bool>(
                  value: _unreadOnly,
                  options: const [false, true],
                  labelOf: (unread) => unread
                      ? NotificationsStrings.unreadOnly
                      : NotificationsStrings.allNotifications,
                  sheetTitle: NotificationsStrings.filterTitle,
                  onChanged: (unread) => setState(() => _unreadOnly = unread),
                ),
              ],
            ),
          ),
          Expanded(
            child: NotificationFeedView(
              key: ValueKey(query),
              query: query,
              empty: EmptyState(
                icon: Icons.notifications_none_rounded,
                title: _unreadOnly
                    ? NotificationsStrings.emptyUnreadTitle
                    : NotificationsStrings.emptyNotificationsTitle,
                message: NotificationsStrings.emptyNotificationsBody,
              ),
              itemBuilder: (context, n) => NotificationCard(
                notification: n,
                onTap: () => openNotification(context, ref, query, n),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MarkAllButton extends StatelessWidget {
  const _MarkAllButton({required this.onPressed});

  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return TextButton(
      onPressed: onPressed,
      style: TextButton.styleFrom(
        minimumSize: const Size(0, 30),
        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        foregroundColor: palette.primary,
        disabledForegroundColor: palette.primary,
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          AppIcon(AppAssets.iconCheck, size: 15, color: palette.primary),
          const SizedBox(width: 5),
          Text(
            NotificationsStrings.markAllRead,
            style: context.type.label.copyWith(
              fontSize: 13,
              fontWeight: FontWeight.w700,
              height: 1.23,
              color: palette.primary,
            ),
          ),
        ],
      ),
    );
  }
}
