import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../../core/widgets/feedback/count_badge.dart';
import '../../../../core/widgets/navigation/app_bars.dart';
import '../../application/cart_controller.dart';
import '../../purchasing_strings.dart';
import '../add_to_items.dart';

/// The bag in the Explore header, with how many items are selected.
class CartButton extends ConsumerWidget {
  const CartButton({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final count = ref.watch(cartProvider.select((items) => items.length));
    return CountBadge(
      count: count,
      child: HeaderIconButton(
        tooltip: PurchasingStrings.selectedItems,
        icon: Icon(
          Icons.shopping_bag_outlined,
          size: 22,
          color: Theme.of(context).colorScheme.onSurface,
        ),
        onPressed: () => openSelectedItems(context),
      ),
    );
  }
}
