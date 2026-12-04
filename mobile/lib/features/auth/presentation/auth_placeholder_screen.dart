import 'package:flutter/material.dart';

import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/brand/brand_lockup.dart';

/// Stand-in for the log-in and sign-up screens until their Figma frames are built.
class AuthPlaceholderScreen extends StatelessWidget {
  const AuthPlaceholderScreen({super.key, required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Scaffold(
      appBar: AppBar(backgroundColor: Colors.transparent, foregroundColor: palette.primary),
      body: Center(
        child: Entrance(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const BrandLockup(scale: 0.8),
              const SizedBox(height: AppSpacing.lg),
              Text(
                title,
                style: context.type.display.copyWith(color: palette.textStrong, fontSize: 32),
              ),
              const SizedBox(height: AppSpacing.xs),
              Text(
                AppStrings.comingSoon,
                style: context.type.body.copyWith(color: palette.textMuted),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
