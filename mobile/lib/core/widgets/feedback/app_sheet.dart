import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../buttons/app_button.dart';

/// Shows a short message in a bottom sheet with one closing action, for explanations that
/// do not deserve their own screen.
Future<void> showMessageSheet(
  BuildContext context, {
  required String title,
  required String message,
  required String actionLabel,
  IconData? icon,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    builder: (context) {
      final palette = context.palette;
      final type = context.type;
      return SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.lg,
            0,
            AppSpacing.lg,
            AppSpacing.lg,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (icon != null) ...[
                CircleAvatar(
                  radius: 28,
                  backgroundColor: palette.highlight,
                  child: Icon(icon, color: palette.primary, size: 28),
                ),
                const SizedBox(height: AppSpacing.md),
              ],
              Text(
                title,
                textAlign: TextAlign.center,
                style: type.title.copyWith(color: palette.textStrong, fontSize: 24, height: 1.2),
              ),
              const SizedBox(height: AppSpacing.xs),
              Text(
                message,
                textAlign: TextAlign.center,
                style: type.bodySmall.copyWith(color: palette.textSubtle),
              ),
              const SizedBox(height: AppSpacing.lg),
              AppButton.primary(label: actionLabel, onPressed: () => Navigator.pop(context)),
            ],
          ),
        ),
      );
    },
  );
}
