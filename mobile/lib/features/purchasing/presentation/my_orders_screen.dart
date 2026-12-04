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
import '../../explore/explore_strings.dart';
import '../application/orders_providers.dart';
import '../purchasing_strings.dart';
import 'widgets/order_parts.dart';

/// The buyer's purchase requests, newest first (`GET /orders?role=buying`). A simple list
/// until the Activity tab (Figma group 07) shows orders with its chips.
class MyOrdersScreen extends ConsumerWidget {
  const MyOrdersScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final orders = ref.watch(myOrdersProvider);
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.md,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );
    return Scaffold(
      appBar: const AppHeaderBar(title: PurchasingStrings.myRequests),
      body: RefreshIndicator(
        color: context.palette.primary,
        onRefresh: () => ref.refresh(myOrdersProvider.future),
        child: switch (orders) {
          AsyncData(:final value) when value.isEmpty => ListView(
            children: [
              const SizedBox(height: AppSpacing.xxl),
              EmptyState(
                icon: Icons.receipt_long_outlined,
                title: PurchasingStrings.noRequestsTitle,
                message: PurchasingStrings.noRequestsBody,
                action: AppButton.secondary(
                  label: PurchasingStrings.browse,
                  expand: false,
                  onPressed: () => context.go(AppRoutes.explore),
                ),
              ),
            ],
          ),
          AsyncData(:final value) => ListView.separated(
            padding: padding,
            itemCount: value.length,
            separatorBuilder: (_, _) => const SizedBox(height: 12),
            itemBuilder: (context, i) => Entrance(
              delay: AppMotion.staggered(i.clamp(0, 8)),
              child: OrderListCard(
                order: value[i],
                onTap: () => context.push(AppRoutes.order(value[i].id)),
              ),
            ),
          ),
          AsyncError(:final error) => ListView(
            children: [
              const SizedBox(height: AppSpacing.xxl),
              EmptyState(
                icon: Icons.cloud_off_outlined,
                title: ExploreStrings.loadFailed,
                message: error is ApiException ? error.message : '',
              ),
            ],
          ),
          _ => ListView.separated(
            padding: padding,
            itemCount: 4,
            separatorBuilder: (_, _) => const SizedBox(height: 12),
            itemBuilder: (_, _) => const Skeleton(height: 92, radius: 16),
          ),
        },
      ),
    );
  }
}
