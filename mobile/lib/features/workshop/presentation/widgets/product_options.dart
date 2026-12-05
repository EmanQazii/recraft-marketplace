import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/network/api_exception.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../../seller/presentation/widgets/listing_options.dart';
import '../../../seller/seller_strings.dart';
import '../../application/workshop_providers.dart';
import '../../data/showcase_repository.dart';
import '../../domain/showcase.dart';
import '../../workshop_strings.dart';

/// The listing options for a product (the same as for a material), plus "Restock".
List<SheetOption<String>> productOptions(CraftsmanProduct product) => [
  ...inventoryOptions(product.actions, product.missingForSubmit),
  if (product.can('restock'))
    const SheetOption(
      value: 'restock',
      label: WorkshopStrings.restock,
      detail: WorkshopStrings.restockDetail,
    ),
];

/// Shows the options for [product], confirms the ones that hide it, and runs the choice.
Future<void> openProductOptions(
  BuildContext context,
  WidgetRef ref,
  CraftsmanProduct product,
) async {
  final action = await showOptionSheet<String>(
    context,
    title: SellerStrings.optionsTitle,
    options: productOptions(product),
  );
  if (action == null || !context.mounted) return;
  final repository = ref.read(showcaseRepositoryProvider);
  final messenger = ScaffoldMessenger.of(context);
  if (action == 'restock') {
    final quantity = await _askQuantity(context, product.quantity);
    if (quantity == null) return;
    try {
      await repository.restock(product.id, quantity);
      messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.restocked)));
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
    ref.refreshProducts();
    return;
  }
  final confirm = switch (action) {
    'archive' => (
      SellerStrings.deactivateTitle,
      SellerStrings.deactivateBody,
      SellerStrings.deactivate,
    ),
    'mark_sold_out' => (SellerStrings.soldTitle, SellerStrings.soldBody, SellerStrings.markSold),
    _ => null,
  };
  if (confirm != null) {
    final ok = await showConfirmSheet(
      context,
      title: confirm.$1,
      message: confirm.$2,
      confirmLabel: confirm.$3,
      cancelLabel: SellerStrings.keepListing,
    );
    if (!ok) return;
  }
  try {
    await repository.actOnProduct(product.id, action);
    messenger.showSnackBar(SnackBar(content: Text(SellerStrings.done(action))));
  } on ApiException catch (error) {
    messenger.showSnackBar(SnackBar(content: Text(error.message)));
  }
  ref.refreshProducts();
}

Future<int?> _askQuantity(BuildContext context, int current) {
  final controller = TextEditingController(text: current > 0 ? '$current' : '');
  return showModalBottomSheet<int>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SheetTitle(WorkshopStrings.restockTitle),
              Text(
                WorkshopStrings.restockBody,
                style: context.type.bodySmall.copyWith(color: context.palette.textSubtle),
              ),
              const SizedBox(height: AppSpacing.md),
              AppTextField(
                label: WorkshopStrings.quantity,
                controller: controller,
                keyboardType: TextInputType.number,
                inputFormatters: [FilteringTextInputFormatter.digitsOnly],
              ),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(
                label: WorkshopStrings.save,
                onPressed: () {
                  final n = int.tryParse(controller.text.trim()) ?? 0;
                  if (n >= 1) Navigator.pop(context, n);
                },
              ),
            ],
          ),
        ),
      ),
    ),
  ).whenComplete(controller.dispose);
}
