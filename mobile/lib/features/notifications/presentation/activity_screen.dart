import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/pill_link.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/inputs/filter_dropdown.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/application/capabilities_provider.dart';
import '../../shell/presentation/widgets/notifications_button.dart';
import '../domain/app_notification.dart';
import '../notifications_strings.dart';
import 'open_notification.dart';
import 'widgets/activity_card.dart';
import 'widgets/notification_feed_view.dart';

/// The label of an Activity chip in the filter.
String chipLabel(NotificationChip? chip) => switch (chip) {
  null => NotificationsStrings.allActivity,
  NotificationChip.buying => NotificationsStrings.buying,
  NotificationChip.selling => NotificationsStrings.selling,
  NotificationChip.crafting => NotificationsStrings.crafting,
  NotificationChip.general => NotificationsStrings.account,
};

/// Figma "Activity Home": what has happened on the user's orders, requests, quotes, jobs
/// and listings, by day. The filter offers the chips the user has (`activity_chips`:
/// selling and crafting only once those profiles exist) and Account.
class ActivityScreen extends ConsumerStatefulWidget {
  const ActivityScreen({super.key});

  @override
  ConsumerState<ActivityScreen> createState() => _ActivityScreenState();
}

class _ActivityScreenState extends ConsumerState<ActivityScreen> {
  NotificationChip? _chip;

  @override
  Widget build(BuildContext context) {
    final chips = ref.watch(capabilitiesProvider).value?.activityChips ?? const ['buying'];
    final options = <NotificationChip?>[
      null,
      ...chips.map(NotificationChip.parse).whereType<NotificationChip>(),
      NotificationChip.general,
    ];
    final query = (chip: _chip, unreadOnly: false);
    final showOrders = _chip == null || _chip == NotificationChip.buying;
    return Scaffold(
      appBar: const TabHeaderBar(
        title: NotificationsStrings.activity,
        actions: [NotificationsButton()],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 10, AppSpacing.pageGutter, 0),
            child: FilterDropdown<NotificationChip?>(
              value: options.contains(_chip) ? _chip : null,
              options: options,
              labelOf: chipLabel,
              sheetTitle: NotificationsStrings.filterTitle,
              onChanged: (chip) => setState(() => _chip = chip),
            ),
          ),
          Expanded(
            child: NotificationFeedView(
              key: ValueKey(query),
              query: query,
              header: showOrders
                  ? PillLink(
                      label: NotificationsStrings.myPurchaseRequests,
                      filled: false,
                      onPressed: () => context.push(AppRoutes.orders),
                    )
                  : null,
              empty: const EmptyState(
                icon: Icons.receipt_long_outlined,
                title: NotificationsStrings.emptyActivityTitle,
                message: NotificationsStrings.emptyActivityBody,
              ),
              itemBuilder: (context, n) => ActivityCard(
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
