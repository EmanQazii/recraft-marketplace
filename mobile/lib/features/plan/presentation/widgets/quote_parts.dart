import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../domain/quote_request.dart';
import '../../plan_strings.dart';
import 'craftsman_pick_card.dart';

/// Figma craftsman response on "Quote Comparison": the craftsman, then their price and time
/// with "View Quote Details" and "Choose This Quote", or where their answer stands.
class InvitationCard extends StatelessWidget {
  const InvitationCard({
    super.key,
    required this.invitation,
    required this.onDetails,
    required this.onChoose,
  });

  final Invitation invitation;
  final VoidCallback onDetails;

  /// Null when this quote cannot be chosen now.
  final VoidCallback? onChoose;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final i = invitation;
    final q = i.quote;
    final c = i.craftsman;

    Widget row(String label, String value) => Padding(
      padding: const EdgeInsets.only(top: 6),
      child: Row(
        children: [
          Expanded(
            child: Text(label, style: type.label.copyWith(color: palette.textStrong)),
          ),
          Text(
            value,
            style: type.label.copyWith(
              fontSize: 17,
              fontWeight: FontWeight.w700,
              color: palette.primary,
            ),
          ),
        ],
      ),
    );

    final (badge, tone, icon) = switch (i.status) {
      'accepted' => ('Accepted', StatusTone.positive, Icons.check_circle_outline_rounded),
      'declined' => (PlanStrings.declined, StatusTone.attention, Icons.cancel_outlined),
      'expired' || 'closed' => (PlanStrings.expired, StatusTone.neutral, Icons.block_outlined),
      _ => (PlanStrings.awaiting, StatusTone.waiting, Icons.schedule_rounded),
    };

    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.fromLTRB(13, 13, 13, 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CraftsmanIdentity(name: c.name, rating: c.ratingAvg, place: c.city),
          if (q != null) ...[
            const SizedBox(height: 4),
            row(PlanStrings.quotedPrice, Formats.money(q.total)),
            row(PlanStrings.completion, PlanStrings.days(q.timelineDays)),
            const SizedBox(height: 6),
            Text(
              q.materialSummary,
              style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
            ),
            if (i.status == 'accepted') ...[
              const SizedBox(height: 8),
              StatusBadge(label: badge, tone: tone, icon: icon),
            ],
            const SizedBox(height: 4),
            SizedBox(
              width: double.infinity,
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                runSpacing: 4,
                children: [
                  TextButton(
                    onPressed: onDetails,
                    style: TextButton.styleFrom(
                      foregroundColor: palette.primary,
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                      textStyle: type.label.copyWith(fontWeight: FontWeight.w700),
                    ),
                    child: const Text(PlanStrings.viewQuote),
                  ),
                  if (onChoose != null)
                    FilledButton(
                      onPressed: onChoose,
                      style: FilledButton.styleFrom(
                        minimumSize: const Size(0, 40),
                        padding: const EdgeInsets.symmetric(horizontal: 14),
                        textStyle: type.label.copyWith(fontWeight: FontWeight.w700),
                      ),
                      child: const Text(PlanStrings.chooseQuote),
                    ),
                ],
              ),
            ),
          ] else ...[
            const SizedBox(height: 10),
            StatusBadge(label: badge, tone: tone, icon: icon),
            if (i.declineReason != null) ...[
              const SizedBox(height: 6),
              Text(
                i.declineReason!,
                style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
              ),
            ] else if (i.status == 'requested' && i.expiresAt != null) ...[
              const SizedBox(height: 6),
              Text(
                PlanStrings.respondBy(i.expiresAt!),
                style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
              ),
            ],
            const SizedBox(height: 4),
          ],
        ],
      ),
    );
  }
}

/// Every line of a quote, its total, timing and notes.
Future<void> showQuoteDetails(BuildContext context, Invitation invitation) {
  final q = invitation.quote!;
  return showModalBottomSheet<void>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) {
      final palette = context.palette;
      final type = context.type;
      Widget line(String label, int amount, {bool strong = false, String? note}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Text.rich(
                TextSpan(
                  text: label,
                  style: (strong ? type.label : type.bodySmall).copyWith(color: palette.textStrong),
                  children: [
                    if (note != null)
                      TextSpan(
                        text: '  $note',
                        style: type.micro.copyWith(color: palette.textSubtle),
                      ),
                  ],
                ),
              ),
            ),
            Text(
              Formats.money(amount),
              style: (strong ? type.label.copyWith(fontSize: 17) : type.bodySmall).copyWith(
                fontWeight: strong ? FontWeight.w700 : null,
                color: strong ? palette.primary : palette.textStrong,
              ),
            ),
          ],
        ),
      );
      return DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.65,
        maxChildSize: 0.92,
        builder: (context, scroll) => ListView(
          controller: scroll,
          padding: const EdgeInsets.fromLTRB(AppSpacing.lg, 0, AppSpacing.lg, AppSpacing.lg),
          children: [
            Text(
              invitation.craftsman.name,
              style: type.headline.copyWith(fontSize: 24, color: palette.textStrong),
            ),
            Text(
              '${PlanStrings.days(q.timelineDays)} · ${PlanStrings.validUntil(q.validUntil)}',
              style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
            ),
            Divider(height: 28, color: palette.line),
            for (final l in q.lines.where((l) => l.type == 'material' || l.type == 'extra'))
              line(
                l.description,
                l.amount,
                note: l.inTotal ? null : '(${PlanStrings.notIncluded})',
              ),
            line(PlanStrings.labour, q.labourFee),
            if (q.deliveryFee > 0) line(PlanStrings.delivery, q.deliveryFee),
            Divider(height: 20, color: palette.line),
            line(PlanStrings.total, q.total, strong: true),
            const SizedBox(height: AppSpacing.sm),
            Row(
              children: [
                Icon(
                  q.delivers ? Icons.local_shipping_outlined : Icons.storefront_outlined,
                  size: 18,
                  color: palette.textSubtle,
                ),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    q.delivers ? PlanStrings.delivered : PlanStrings.collect,
                    style: type.bodySmall.copyWith(color: palette.textSubtle),
                  ),
                ),
              ],
            ),
            if (q.notes != null) ...[
              const SizedBox(height: AppSpacing.sm),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: palette.highlight,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(q.notes!, style: type.bodySmall.copyWith(color: palette.textStrong)),
              ),
            ],
          ],
        ),
      );
    },
  );
}
