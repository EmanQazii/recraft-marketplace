import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/tokens/app_dimens.dart';

enum AppButtonVariant {
  /// Filled terracotta: the one main action of a screen (Figma "ReBuild / Primary action").
  primary,

  /// Outlined olive companion (Figma "ReCraft / Secondary action").
  secondary,
}

/// The app's action button: 48 px pill, full width by default, a press animation and a
/// loading state. Colours and shape come from the theme (AppTheme), not from here.
class AppButton extends StatelessWidget {
  const AppButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.variant = AppButtonVariant.primary,
    this.icon,
    this.loading = false,
    this.expand = true,
  });

  const AppButton.primary({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.loading = false,
    this.expand = true,
  }) : variant = AppButtonVariant.primary;

  const AppButton.secondary({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.loading = false,
    this.expand = true,
  }) : variant = AppButtonVariant.secondary;

  final String label;

  /// Null disables the button.
  final VoidCallback? onPressed;
  final AppButtonVariant variant;

  /// Optional trailing icon.
  final IconData? icon;

  /// Shows a spinner and ignores taps.
  final bool loading;

  /// Fill the available width.
  final bool expand;

  @override
  Widget build(BuildContext context) {
    final onTap = loading ? null : onPressed;
    final content = AnimatedSwitcher(
      duration: AppMotion.fast,
      child: loading ? const _Spinner() : _Label(label: label, icon: icon),
    );

    final button = switch (variant) {
      AppButtonVariant.primary => FilledButton(onPressed: onTap, child: content),
      AppButtonVariant.secondary => OutlinedButton(onPressed: onTap, child: content),
    };

    return PressScale(
      enabled: onTap != null,
      child: expand ? SizedBox(width: double.infinity, child: button) : button,
    );
  }
}

class _Label extends StatelessWidget {
  const _Label({required this.label, this.icon});

  final String label;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    if (icon == null) return Text(label);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis)),
        const SizedBox(width: AppSpacing.xs),
        Icon(icon, size: 18),
      ],
    );
  }
}

class _Spinner extends StatelessWidget {
  const _Spinner();

  @override
  Widget build(BuildContext context) {
    return SizedBox.square(
      dimension: 20,
      child: CircularProgressIndicator(
        strokeWidth: 2,
        color: DefaultTextStyle.of(context).style.color,
      ),
    );
  }
}
