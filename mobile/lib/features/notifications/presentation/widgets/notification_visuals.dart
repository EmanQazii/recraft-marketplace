import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../domain/app_notification.dart';
import '../../notifications_strings.dart';

const _bad = {'reject', 'rejected', 'remove', 'cancelled', 'expired', 'declined', 'disputed'};
const _good = {'approve', 'accepted', 'confirmed', 'completed', 'unsuspend'};

/// The Figma category icon and the small olive kind line for a notification.
extension NotificationVisuals on AppNotification {
  String get iconAsset {
    if (_bad.contains(event) || event == 'suspend' || event == 'no_response') {
      return AppAssets.iconAlert;
    }
    if (_good.contains(event) || subject == 'profile') return AppAssets.iconCheck;
    return switch (subject) {
      'order' || 'listing' => AppAssets.iconBox,
      'product' || 'portfolio_item' => AppAssets.iconStore,
      'job' || 'request' || 'quote' || 'review' => AppAssets.iconTool,
      _ => AppAssets.iconBell,
    };
  }

  String get kindLabel => switch (subject) {
    'order' when event == 'placed' => NotificationsStrings.newPurchaseRequest,
    'order' => NotificationsStrings.purchaseRequestUpdate,
    'request' when event == 'received' => NotificationsStrings.projectRequestReceived,
    'request' => NotificationsStrings.projectRequestUpdate,
    'quote' when event == 'received' || event == 'revised' => NotificationsStrings.quoteReceived,
    'quote' when event == 'accepted' => NotificationsStrings.quoteAccepted,
    'quote' => NotificationsStrings.quoteUpdate,
    'job' => NotificationsStrings.projectStatus,
    'listing' => NotificationsStrings.materialListing,
    'product' => NotificationsStrings.productListing,
    'portfolio_item' => NotificationsStrings.portfolio,
    'profile' => NotificationsStrings.account,
    'review' => NotificationsStrings.review,
    'report' => NotificationsStrings.report,
    _ => NotificationsStrings.update,
  };
}

/// The category icon on an ivory tile: a 36 px circle in Notifications, a 63 × 66 photo
/// slot in Activity (notifications carry no photo).
class NotificationIcon extends StatelessWidget {
  const NotificationIcon({super.key, required this.asset, this.large = false});

  final String asset;
  final bool large;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      width: large ? 63 : 36,
      height: large ? 66 : 36,
      decoration: BoxDecoration(
        color: large ? palette.highlight : palette.background,
        borderRadius: BorderRadius.circular(large ? 10 : 18),
      ),
      alignment: Alignment.center,
      child: AppIcon(asset, size: large ? 26 : 18, color: palette.textStrong),
    );
  }
}
