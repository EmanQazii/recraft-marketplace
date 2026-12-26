import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../domain/order.dart';
import '../../purchasing_strings.dart';

/// Figma status pill ("◷ Pending"), coloured by how the order is going.
class OrderStatusPill extends StatelessWidget {
  const OrderStatusPill({super.key, required this.status, this.label});

  final OrderStatus status;

  /// Overrides the buyer's wording, e.g. the seller's "Accepted" for confirmed.
  final String? label;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final (icon, background, foreground) = switch (status) {
      OrderStatus.placed ||
      OrderStatus.feeRevised => (Icons.schedule_rounded, palette.highlight, palette.textStrong),
      OrderStatus.rejected || OrderStatus.cancelled || OrderStatus.expired => (
        Icons.block_rounded,
        palette.danger.withValues(alpha: 0.1),
        palette.danger,
      ),
      OrderStatus.disputed => (
        Icons.report_gmailerrorred_rounded,
        palette.warm.withValues(alpha: 0.18),
        palette.textStrong,
      ),
      _ => (Icons.check_circle_outline_rounded, palette.selection, palette.primary),
    };
    return AnimatedContainer(
      duration: AppMotion.medium,
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(14)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: foreground),
          const SizedBox(width: 5),
          Text(
            label ?? status.label,
            style: context.type.micro.copyWith(fontWeight: FontWeight.w500, color: foreground),
          ),
        ],
      ),
    );
  }
}

/// Label/value rows in a cream card, the last one optionally emphasised as the total
/// (Figma "Request summary").
class SummaryCard extends StatelessWidget {
  const SummaryCard({super.key, required this.rows, this.total, this.trailing});

  final List<(String, String)> rows;
  final (String, String)? total;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    Widget row(String label, String value, {bool strong = false}) => Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Expanded(
            child: Text(
              label,
              style: strong
                  ? type.label.copyWith(fontSize: 15, color: palette.textStrong)
                  : type.note.copyWith(color: palette.textSubtle),
            ),
          ),
          Text(
            value,
            style: strong
                ? type.label.copyWith(
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: palette.primary,
                  )
                : type.label.copyWith(color: palette.textStrong),
          ),
        ],
      ),
    );
    return SurfaceCard(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 10),
      child: Column(
        children: [
          for (final (label, value) in rows) row(label, value),
          if (total != null) ...[
            Divider(height: 14, color: palette.line),
            row(total!.$1, total!.$2, strong: true),
          ],
          if (trailing != null) ...[Divider(height: 14, color: palette.line), trailing!],
        ],
      ),
    );
  }
}

/// The order's history as a vertical timeline, newest at the bottom.
class OrderTimeline extends StatelessWidget {
  const OrderTimeline({super.key, required this.events});

  final List<OrderEvent> events;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      children: [
        for (final (i, event) in events.indexed)
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SizedBox(
                  width: 22,
                  child: Column(
                    children: [
                      Container(
                        margin: const EdgeInsets.only(top: 3),
                        width: 12,
                        height: 12,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: i == events.length - 1 ? palette.primary : palette.field,
                          border: Border.all(color: palette.primary, width: 2),
                        ),
                      ),
                      if (i < events.length - 1)
                        Expanded(child: Container(width: 2, color: palette.line)),
                    ],
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.only(bottom: 14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          event.status.label,
                          style: type.label.copyWith(color: palette.textStrong),
                        ),
                        Text(
                          Formats.dateTime(event.at),
                          style: type.micro.copyWith(color: palette.textSubtle),
                        ),
                        if (event.note != null && event.note!.isNotEmpty)
                          Text(event.note!, style: type.note.copyWith(color: palette.textStrong)),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}

/// A compact order row for lists: reference, provider, items, total and status.
class OrderListCard extends StatelessWidget {
  const OrderListCard({super.key, required this.order, required this.onTap});

  final Order order;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final first = order.items.isEmpty ? '' : order.items.first.title;
    final more = order.items.length > 1 ? ' + ${order.items.length - 1} more' : '';
    return PressScale(
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 16,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(
                width: 64,
                height: 64,
                child: NetImage(url: order.items.firstOrNull?.thumbUrl, radius: 10),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '$first$more',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                          ),
                        ),
                        const SizedBox(width: AppSpacing.xs),
                        OrderStatusPill(status: order.status),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(
                      '${order.reference} · ${order.providerName} · ${Formats.date(order.createdAt)}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.micro.copyWith(color: palette.textSubtle),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      Formats.money(order.total),
                      style: type.label.copyWith(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: palette.primary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Section title used on the purchasing screens ("Selected items", "Buyer details").
class PurchasingHeading extends StatelessWidget {
  const PurchasingHeading(this.title, {super.key});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.lg, bottom: AppSpacing.xs),
      child: Semantics(
        header: true,
        child: Text(
          title,
          style: context.type.headline.copyWith(fontSize: 22, color: context.palette.textStrong),
        ),
      ),
    );
  }
}

/// The note under totals: "No payment is collected in ReCraft."
class PurchasingFootnote extends StatelessWidget {
  const PurchasingFootnote({super.key});

  @override
  Widget build(BuildContext context) => Text(
    PurchasingStrings.noPayment,
    textAlign: TextAlign.center,
    style: context.type.micro.copyWith(color: context.palette.textSubtle),
  );
}
