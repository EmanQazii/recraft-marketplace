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
import '../../explore/explore_strings.dart';
import '../application/seller_providers.dart';
import '../domain/seller_order.dart';
import '../seller_strings.dart';
import 'widgets/request_card.dart';

/// Figma "ReCraft · Purchase Requests" (183:1912): orders to the seller
/// (`GET /orders?role=selling`), newest first. "Pending" is waiting for the seller's answer;
/// "Responded" is everything after it.
class SellerRequestsScreen extends ConsumerStatefulWidget {
  const SellerRequestsScreen({super.key});

  @override
  ConsumerState<SellerRequestsScreen> createState() => _SellerRequestsScreenState();
}

class _SellerRequestsScreenState extends ConsumerState<SellerRequestsScreen> {
  RequestFilter _filter = RequestFilter.all;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final requests = ref.watch(sellerRequestsProvider(_filter));
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.xs,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );
    final Widget body = switch (requests) {
      AsyncData(:final value) when value.isEmpty => ListView(
        children: const [
          SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.receipt_long_outlined,
            title: SellerStrings.noRequestsTitle,
            message: SellerStrings.noRequestsBody,
          ),
        ],
      ),
      AsyncData(:final value) => ListView.separated(
        padding: padding,
        itemCount: value.length,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (context, i) => Entrance(
          key: ValueKey(value[i].id),
          delay: AppMotion.staggered(i.clamp(0, 6)),
          child: SellerRequestCard(
            order: value[i],
            onTap: () => context.push(AppRoutes.sellerRequest(value[i].id)),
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
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: () => ref.invalidate(sellerRequestsProvider(_filter)),
            ),
          ),
        ],
      ),
      _ => ListView.separated(
        padding: padding,
        itemCount: 4,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (_, _) => const Skeleton(height: 118, radius: 16),
      ),
    };

    return Scaffold(
      appBar: const AppHeaderBar(title: SellerStrings.requestsTitle),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.sm,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            child: SegmentedTabs(
              labels: SellerStrings.requestTabs,
              selected: _filter.index,
              onChanged: (i) => setState(() => _filter = RequestFilter.values[i]),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => ref.refresh(sellerRequestsProvider(_filter).future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(key: ValueKey(_filter), child: body),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
