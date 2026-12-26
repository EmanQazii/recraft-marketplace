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
import '../../reviews/application/reviews_providers.dart';
import '../../reviews/reviews_strings.dart';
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
/// selling and crafting only once those profiles exist) and Account. Buying shows links to the
/// purchase requests and, when something is waiting, the reviews to write.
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
    final toReview = ref.watch(toReviewProvider).value?.length ?? 0;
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
                  ? Wrap(
                      spacing: AppSpacing.xs,
                      runSpacing: AppSpacing.xs,
                      children: [
                        PillLink(
                          label: NotificationsStrings.myPurchaseRequests,
                          filled: false,
                          onPressed: () => context.push(AppRoutes.orders),
                        ),
                        if (toReview > 0)
                          PillLink(
                            label: ReviewsStrings.toReviewCount(toReview),
                            onPressed: () => context.push(AppRoutes.toReview),
                          ),
                      ],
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
