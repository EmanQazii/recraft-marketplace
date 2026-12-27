import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/result_badge.dart';
import '../application/orders_providers.dart';
import '../purchasing_strings.dart';
import 'widgets/order_parts.dart';

/// Figma "ReCraft · Request Confirmation" (171:1598). With several items there is one
/// request per item; any that could not be sent are listed with the reason and stay in
/// Selected Items.
class RequestSubmittedScreen extends StatelessWidget {
  const RequestSubmittedScreen({super.key, required this.results});

  final List<PlacementResult> results;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final sent = [
      for (final r in results)
        if (r.ok) r.order!,
    ];
    final failed = [
      for (final r in results)
        if (!r.ok) r,
    ];
    final allFailed = sent.isEmpty;
    final total = sent.fold<int>(0, (sum, o) => sum + o.total);

    final title = allFailed
        ? PurchasingStrings.failedTitle
        : failed.isEmpty
        ? PurchasingStrings.submittedTitle
        : PurchasingStrings.partlyTitle;
    final body = sent.length > 1
        ? PurchasingStrings.submittedManyBody(sent.length)
        : PurchasingStrings.submittedBody;

    final sections = <Widget>[
      const SizedBox(height: AppSpacing.xl),
      Center(child: ResultBadge(success: !allFailed)),
      const SizedBox(height: AppSpacing.lg),
      Text(
        title,
        textAlign: TextAlign.center,
        style: type.title.copyWith(color: palette.textStrong),
      ),
      if (!allFailed) ...[
        const SizedBox(height: AppSpacing.sm),
        Text(
          body,
          textAlign: TextAlign.center,
          style: type.bodySmall.copyWith(color: palette.textSubtle),
        ),
      ],
      const SizedBox(height: AppSpacing.lg),
      if (sent.isNotEmpty)
        SummaryCard(
          rows: [
            (PurchasingStrings.requestId, sent.map((o) => o.reference).join(', ')),
            (
              PurchasingStrings.requestedItems,
              '${sent.fold<int>(0, (n, o) => n + o.items.fold<int>(0, (m, i) => m + i.quantity))}',
            ),
          ],
          total: (PurchasingStrings.estimatedTotal, Formats.money(total)),
          trailing: Row(
            children: [
              Expanded(
                child: Text(
                  PurchasingStrings.status,
                  style: type.note.copyWith(color: palette.textSubtle),
                ),
              ),
              OrderStatusPill(status: sent.first.status),
            ],
          ),
        ),
      for (final f in failed) ...[
        const SizedBox(height: AppSpacing.sm),
        SurfaceCard(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.error_outline_rounded, color: palette.danger, size: 20),
              const SizedBox(width: AppSpacing.xs),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${f.item.title} · ${PurchasingStrings.notSent}',
                      style: type.label.copyWith(color: palette.textStrong),
                    ),
                    Text(
                      f.error?.message ?? '',
                      style: type.note.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
      if (!allFailed) ...[
        const PurchasingHeading(PurchasingStrings.whatNext),
        for (final (i, step) in const [
          PurchasingStrings.next1,
          PurchasingStrings.next2,
          PurchasingStrings.next3,
        ].indexed)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                CircleAvatar(
                  radius: 11,
                  backgroundColor: palette.timberTint,
                  child: Text(
                    '${i + 1}',
                    style: type.micro.copyWith(
                      fontWeight: FontWeight.w700,
                      color: palette.textStrong,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(step, style: type.bodySmall.copyWith(color: palette.textStrong)),
                ),
              ],
            ),
          ),
      ],
      const SizedBox(height: AppSpacing.lg),
      if (sent.isNotEmpty)
        AppButton.primary(
          label: sent.length == 1 ? PurchasingStrings.viewRequest : PurchasingStrings.viewRequests,
          onPressed: () => sent.length == 1
              ? context.pushReplacement(AppRoutes.order(sent.first.id))
              : context.pushReplacement(AppRoutes.orders),
        ),
      if (failed.isNotEmpty) ...[
        const SizedBox(height: AppSpacing.sm),
        AppButton.secondary(
          label: PurchasingStrings.backToItems,
          onPressed: () => context.pushReplacement(AppRoutes.selectedItems),
        ),
      ],
      const SizedBox(height: AppSpacing.sm),
      AppButton.secondary(
        label: PurchasingStrings.backToExplore,
        onPressed: () => context.go(AppRoutes.explore),
      ),
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (final (i, s) in sections.indexed)
                Entrance(delay: AppMotion.staggered(2 + i ~/ 2), child: s),
            ],
          ),
        ),
      ),
    );
  }
}
