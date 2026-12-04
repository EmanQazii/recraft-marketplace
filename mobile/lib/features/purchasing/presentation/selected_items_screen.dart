import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../application/cart_controller.dart';
import '../domain/cart_item.dart';
import '../purchasing_strings.dart';
import 'widgets/cart_item_card.dart';

/// Figma "ReCraft · Selected Items" (171:1560): the items picked from Explore with their
/// quantities, the estimated total and "Continue to Request".
class SelectedItemsScreen extends ConsumerWidget {
  const SelectedItemsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final items = ref.watch(cartProvider);
    final cart = ref.read(cartProvider.notifier);
    final total = items.fold<int>(0, (sum, i) => sum + i.subtotal);

    return Scaffold(
      appBar: const AppHeaderBar(title: PurchasingStrings.selectedItems),
      body: items.isEmpty
          ? Center(
              child: EmptyState(
                icon: Icons.shopping_bag_outlined,
                title: PurchasingStrings.emptyCartTitle,
                message: PurchasingStrings.emptyCartBody,
                action: AppButton.secondary(
                  label: PurchasingStrings.browse,
                  expand: false,
                  onPressed: () => context.go(AppRoutes.explore),
                ),
              ),
            )
          : ListView.separated(
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.pageGutter,
                AppSpacing.lg,
                AppSpacing.pageGutter,
                AppSpacing.lg,
              ),
              itemCount: items.length,
              separatorBuilder: (_, _) => const SizedBox(height: 14),
              itemBuilder: (context, i) {
                final item = items[i];
                return Entrance(
                  key: ValueKey(item.key),
                  delay: AppMotion.staggered(i),
                  child: CartItemCard(
                    item: item,
                    onQuantity: (q) => cart.setQuantity(item, q),
                    onRemove: () => cart.remove(item),
                    onOpen: () => context.push(
                      item.kind == CartKind.listing
                          ? AppRoutes.listing(item.id)
                          : AppRoutes.product(item.id),
                    ),
                  ),
                );
              },
            ),
      bottomNavigationBar: items.isEmpty
          ? null
          : _TotalBar(total: total, onContinue: () => context.push(AppRoutes.purchaseRequest)),
    );
  }
}

class _TotalBar extends StatelessWidget {
  const _TotalBar({required this.total, required this.onContinue});

  final int total;
  final VoidCallback onContinue;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: palette.background,
        border: Border(top: BorderSide(color: palette.line)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.screenGutter,
            12,
            AppSpacing.screenGutter,
            12,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      PurchasingStrings.itemsTotal,
                      style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                    ),
                  ),
                  // The total counts up or down to the new value.
                  TweenAnimationBuilder<double>(
                    tween: Tween(end: total.toDouble()),
                    duration: AppMotion.medium,
                    curve: AppMotion.decelerate,
                    builder: (context, value, _) => Text(
                      Formats.money(value.round()),
                      style: type.label.copyWith(
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        color: palette.primary,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              AppButton.primary(label: PurchasingStrings.continueToRequest, onPressed: onContinue),
            ],
          ),
        ),
      ),
    );
  }
}
