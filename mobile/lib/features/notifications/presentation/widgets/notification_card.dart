import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/buttons/pill_link.dart';
import '../../../../core/widgets/feedback/unread_dot.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../domain/app_notification.dart';
import '../../notifications_strings.dart';
import 'feed_card.dart';
import 'feed_text.dart';
import 'notification_visuals.dart';

/// Figma "Feed row · n": category icon, title, detail, time, chevron and the unread dot.
/// A rejection shows the admin's reason in its own box and a way to fix it.
class NotificationCard extends StatelessWidget {
  const NotificationCard({super.key, required this.notification, required this.onTap});

  final AppNotification notification;
  final VoidCallback onTap;

  String get _fixLabel => switch (notification.subject) {
    'profile' => NotificationsStrings.viewApplication,
    'portfolio_item' => NotificationsStrings.openPortfolio,
    _ => NotificationsStrings.editAndResubmit,
  };

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final text = FeedText.of(context);
    final n = notification;
    final reason = n.isRejection ? n.body : null;
    return Semantics(
      button: true,
      child: FeedCard(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                NotificationIcon(asset: n.iconAsset),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(n.title, style: text.title),
                      if (n.body != null && reason == null) ...[
                        const SizedBox(height: 4),
                        Text(
                          n.body!,
                          maxLines: 3,
                          overflow: TextOverflow.ellipsis,
                          style: text.body,
                        ),
                      ],
                      const SizedBox(height: 4),
                      Text(Formats.time(n.createdAt), style: text.time),
                    ],
                  ),
                ),
                const SizedBox(width: 10),
                Column(
                  children: [
                    AppIcon(AppAssets.iconChevronRight, size: 16, color: palette.textStrong),
                    const SizedBox(height: 6),
                    UnreadDot(visible: n.unread),
                  ],
                ),
              ],
            ),
            if (n.isRejection) ...[
              if (reason != null) ...[const SizedBox(height: 9), _RejectionReason(reason)],
              const SizedBox(height: 9),
              PillLink(label: _fixLabel, onPressed: onTap),
            ],
          ],
        ),
      ),
    );
  }
}

class _RejectionReason extends StatelessWidget {
  const _RejectionReason(this.reason);

  final String reason;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final style = context.type.label.copyWith(fontSize: 13, height: 1.23);
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: palette.accentTint,
        borderRadius: BorderRadius.circular(AppRadii.field),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            NotificationsStrings.rejectionReason,
            style: style.copyWith(fontWeight: FontWeight.w700, color: palette.accent),
          ),
          const SizedBox(height: 4),
          Text(
            reason,
            style: style.copyWith(fontWeight: FontWeight.w400, color: palette.textStrong),
          ),
        ],
      ),
    );
  }
}
