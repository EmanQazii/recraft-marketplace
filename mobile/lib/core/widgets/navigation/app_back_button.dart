import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../constants/app_assets.dart';
import '../../constants/app_strings.dart';
import '../../motion/motion.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// Figma "ReCraft / Back action": a 44 px target with the olive arrow. Pops the current
/// route unless [onPressed] says otherwise.
class AppBackButton extends StatelessWidget {
  const AppBackButton({super.key, this.onPressed});

  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return PressScale(
      pressedScale: 0.88,
      child: IconButton(
        tooltip: AppStrings.back,
        onPressed: onPressed ?? () => context.pop(),
        constraints: const BoxConstraints.tightFor(
          width: AppSizes.tapTarget,
          height: AppSizes.tapTarget,
        ),
        padding: EdgeInsets.zero,
        icon: const AppIcon(AppAssets.iconBack),
      ),
    );
  }
}
