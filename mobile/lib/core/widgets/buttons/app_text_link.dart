import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// An underlined terracotta text action with a 44 px tall target ("Log In",
/// "Forgot Password?", "Create Account" in Figma).
class AppTextLink extends StatelessWidget {
  const AppTextLink({super.key, required this.label, required this.onPressed});

  final String label;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return PressScale(
      pressedScale: 0.94,
      child: TextButton(
        onPressed: onPressed,
        style: TextButton.styleFrom(
          foregroundColor: palette.accent,
          minimumSize: const Size(AppSizes.tapTarget, AppSizes.tapTarget),
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.xxs),
          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
          textStyle: context.type.label.copyWith(
            height: 20 / 14,
            decoration: TextDecoration.underline,
            decorationColor: palette.accent,
          ),
        ),
        child: Text(label),
      ),
    );
  }
}
