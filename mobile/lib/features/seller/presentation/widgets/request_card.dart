import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../purchasing/domain/order.dart';
import '../../../purchasing/presentation/widgets/order_parts.dart';
import '../../domain/seller_order.dart';
import '../../seller_strings.dart';

/// Figma request card on "Purchase Requests": the buyer, the status, what they asked for,
/// how many items and when, and "View Request".
class SellerRequestCard extends StatelessWidget {
  const SellerRequestCard({super.key, required this.order, required this.onTap});

  final Order order;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final o = order;
    return PressScale(
      pressedScale: 0.98,
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.fromLTRB(14, 14, 14, 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      o.contactName,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(
                        fontSize: 17,
                        fontWeight: FontWeight.w600,
                        color: palette.textStrong,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  OrderStatusPill(status: o.status, label: o.status.sellerLabel),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                o.items.map((i) => i.title).join(' · '),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: type.body.copyWith(fontSize: 15, color: palette.textStrong),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      '${SellerStrings.itemsCount(o.items.length)}  ·  ${Formats.shortDate(o.createdAt)}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
                    ),
                  ),
                  const SizedBox(width: 8),
                  OutlinedButton(
                    onPressed: onTap,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: palette.primary,
                      minimumSize: const Size(0, 36),
                      padding: const EdgeInsets.symmetric(horizontal: 14),
                      side: BorderSide(color: palette.line),
                      shape: const StadiumBorder(),
                      textStyle: type.label.copyWith(fontWeight: FontWeight.w700),
                    ),
                    child: const Text(SellerStrings.viewRequest),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
