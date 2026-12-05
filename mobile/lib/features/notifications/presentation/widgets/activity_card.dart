import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../domain/app_notification.dart';
import 'feed_card.dart';
import 'feed_text.dart';
import 'notification_visuals.dart';

/// Figma "Feed row · a": the kind of update, the title, the detail and the time, with a
/// chevron to open the item.
class ActivityCard extends StatelessWidget {
  const ActivityCard({super.key, required this.notification, required this.onTap});

  final AppNotification notification;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final text = FeedText.of(context);
    final n = notification;
    return Semantics(
      button: true,
      child: FeedCard(
        onTap: onTap,
        padding: const EdgeInsets.all(11),
        child: Row(
          children: [
            NotificationIcon(asset: n.iconAsset, large: true),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(n.kindLabel, style: text.kind),
                  const SizedBox(height: 4),
                  Text(n.title, style: text.title),
                  if (n.body != null) ...[
                    const SizedBox(height: 4),
                    Text(n.body!, maxLines: 3, overflow: TextOverflow.ellipsis, style: text.body),
                  ],
                  const SizedBox(height: 4),
                  Text(Formats.time(n.createdAt), style: text.time),
                ],
              ),
            ),
            const SizedBox(width: 10),
            AppIcon(AppAssets.iconChevronRight, size: 17, color: context.palette.textStrong),
          ],
        ),
      ),
    );
  }
}
