import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../purchasing_strings.dart';
import 'delivery_location_card.dart';

/// Sets or changes the buyer's saved location from anywhere: Profile & Settings and a plan.
Future<void> showLocationSheet(BuildContext context, {VoidCallback? onSaved}) =>
    showModalBottomSheet<void>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      builder: (context) {
        final palette = context.palette;
        final type = context.type;
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(AppSpacing.lg, 0, AppSpacing.lg, AppSpacing.lg),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  PurchasingStrings.myLocation,
                  style: type.tabTitle.copyWith(color: palette.textStrong),
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  PurchasingStrings.myLocationBody,
                  style: type.bodySmall.copyWith(color: palette.textSubtle),
                ),
                const SizedBox(height: AppSpacing.md),
                DeliveryLocationCard(
                  emptyTitle: PurchasingStrings.locationNotSet,
                  emptyBody: PurchasingStrings.locationNotSetBody,
                  onSaved: onSaved,
                ),
                const SizedBox(height: AppSpacing.md),
                AppButton.brand(
                  label: PurchasingStrings.done,
                  onPressed: () => Navigator.pop(context),
                ),
              ],
            ),
          ),
        );
      },
    );
