import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../application/cart_controller.dart';
import '../domain/cart_item.dart';
import '../purchasing_strings.dart';

/// Adds [item] to Selected Items. Materials stay on the page with a "View" shortcut;
/// products go straight to Selected Items, matching "Request Product".
void addToItems(BuildContext context, WidgetRef ref, CartItem item, {bool open = false}) {
  HapticFeedback.mediumImpact();
  ref.read(cartProvider.notifier).add(item);
  if (open) {
    openSelectedItems(context);
    return;
  }
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(
        duration: const Duration(seconds: 3),
        content: Text(PurchasingStrings.added(item.title)),
        action: SnackBarAction(
          label: PurchasingStrings.view,
          onPressed: () => openSelectedItems(context),
        ),
      ),
    );
}

/// Opens Selected Items, closing any "added" message so it does not follow along.
void openSelectedItems(BuildContext context) {
  ScaffoldMessenger.of(context).hideCurrentSnackBar();
  context.push(AppRoutes.selectedItems);
}
