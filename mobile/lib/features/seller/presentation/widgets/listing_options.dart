import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/network/api_exception.dart';
import '../../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../application/seller_providers.dart';
import '../../data/seller_repository.dart';
import '../../domain/seller_listing.dart';
import '../../seller_strings.dart';

/// The Figma "Listing options" choices the backend allows for [listing] now.
List<SheetOption<String>> listingOptions(SellerListing listing) =>
    inventoryOptions(listing.actions, listing.missingForSubmit);

/// The options for any item for sale, from the actions the backend allows on it.
List<SheetOption<String>> inventoryOptions(List<String> actions, List<String> missing) => [
  if (actions.contains('submit') && missing.isEmpty)
    const SheetOption(
      value: 'submit',
      label: SellerStrings.submit,
      detail: SellerStrings.submitDetail,
    ),
  if (actions.contains('mark_sold_out'))
    const SheetOption(
      value: 'mark_sold_out',
      label: SellerStrings.markSold,
      detail: SellerStrings.markSoldDetail,
    ),
  if (actions.contains('archive'))
    const SheetOption(
      value: 'archive',
      label: SellerStrings.deactivate,
      detail: SellerStrings.deactivateDetail,
    ),
  if (actions.contains('relist'))
    const SheetOption(
      value: 'relist',
      label: SellerStrings.relist,
      detail: SellerStrings.relistDetail,
    ),
];

/// Shows the options for [listing], confirms the ones that take it away from buyers, and
/// runs the chosen one.
Future<void> openListingOptions(BuildContext context, WidgetRef ref, SellerListing listing) async {
  final action = await showOptionSheet<String>(
    context,
    title: SellerStrings.optionsTitle,
    options: listingOptions(listing),
  );
  if (action == null || !context.mounted) return;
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
    if (!ok || !context.mounted) return;
  }
  final messenger = ScaffoldMessenger.of(context);
  try {
    await ref.read(sellerRepositoryProvider).act(listing.id, action);
    messenger.showSnackBar(SnackBar(content: Text(SellerStrings.done(action))));
  } on ApiException catch (error) {
    messenger.showSnackBar(SnackBar(content: Text(error.message)));
  }
  ref.refreshListings();
}
