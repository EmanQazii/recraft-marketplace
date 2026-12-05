import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../core/constants/app_assets.dart';
import '../../../../core/widgets/feedback/count_badge.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../../../core/widgets/navigation/app_bars.dart';
import '../../application/badges_provider.dart';
import '../../shell_strings.dart';

/// The bell in tab headers, with the unread notification count.
class NotificationsButton extends ConsumerWidget {
  const NotificationsButton({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final unread = ref.watch(badgesProvider.select((b) => b.notifications));
    return CountBadge(
      count: unread,
      child: HeaderIconButton(
        tooltip: ShellStrings.notifications,
        icon: const AppIcon(AppAssets.iconBell),
        onPressed: () => context.push(AppRoutes.notifications),
      ),
    );
  }
}
