import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../buttons/app_button.dart';

/// Asks to confirm an action in a bottom sheet (Figma "ReCraft · Confirm log out"): a
/// title, a line of explanation, the terracotta action and an outlined way out.
/// Completes with true only when the action is chosen.
Future<bool> showConfirmSheet(
  BuildContext context, {
  required String title,
  required String message,
  required String confirmLabel,
  required String cancelLabel,
}) async {
  final confirmed = await showModalBottomSheet<bool>(
    context: context,
    useRootNavigator: true,
    builder: (context) {
      final palette = context.palette;
      final type = context.type;
      return SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: type.headline.copyWith(color: palette.textStrong, fontSize: 24)),
              const SizedBox(height: 10),
              Text(message, style: type.bodySmall.copyWith(color: palette.textSubtle)),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(label: confirmLabel, onPressed: () => Navigator.pop(context, true)),
              const SizedBox(height: 10),
              AppButton.secondary(
                label: cancelLabel,
                onPressed: () => Navigator.pop(context, false),
              ),
            ],
          ),
        ),
      );
    },
  );
  return confirmed ?? false;
}
