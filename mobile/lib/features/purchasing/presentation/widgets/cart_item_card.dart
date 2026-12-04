import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/inputs/quantity_stepper.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../domain/cart_item.dart';
import '../../purchasing_strings.dart';

/// Figma "Selected Items" card: photo, title, seller and city, price, availability,
/// subtotal, then the quantity stepper and Remove.
class CartItemCard extends StatelessWidget {
  const CartItemCard({
    super.key,
    required this.item,
    required this.onQuantity,
    required this.onRemove,
    this.onOpen,
  });

  final CartItem item;
  final ValueChanged<int> onQuantity;
  final VoidCallback onRemove;
  final VoidCallback? onOpen;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    TextStyle small([Color? color]) => type.micro.copyWith(color: color ?? palette.textSubtle);
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(14),
      child: Column(
        children: [
          GestureDetector(
            onTap: onOpen,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(width: 88, height: 72, child: NetImage(url: item.photoUrl, radius: 10)),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        item.title,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                      ),
                      Text(
                        [item.provider, ?item.city].join(' · '),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: small(),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        Formats.money(item.unitPrice),
                        style: type.label.copyWith(color: palette.primary),
                      ),
                      Text(
                        [
                          ?item.details,
                          PurchasingStrings.availableCount(item.maxQuantity),
                        ].join(' · '),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: small(),
                      ),
                      const SizedBox(height: 2),
                      Text.rich(
                        TextSpan(
                          children: [
                            TextSpan(
                              text: '${PurchasingStrings.subtotal}  ',
                              style: small(
                                palette.textStrong,
                              ).copyWith(fontWeight: FontWeight.w500),
                            ),
                            TextSpan(
                              text: Formats.money(item.subtotal),
                              style: small(palette.textStrong),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Divider(height: 24, color: palette.line),
          Row(
            children: [
              Text(PurchasingStrings.qty, style: small(palette.textStrong)),
              const SizedBox(width: 12),
              QuantityStepper(value: item.quantity, max: item.maxQuantity, onChanged: onQuantity),
              // Shrinks rather than overflowing on narrow phones.
              Expanded(
                child: Align(
                  alignment: Alignment.centerRight,
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    child: TextButton(
                      onPressed: onRemove,
                      style: TextButton.styleFrom(foregroundColor: palette.accent),
                      child: const Text(PurchasingStrings.remove),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
