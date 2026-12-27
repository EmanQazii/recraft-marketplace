import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/tokens/app_dimens.dart';
import '../brand/brand_lockup.dart';
import '../navigation/app_back_button.dart';
import '../surfaces/wood.dart';

/// The row at the top of the entry screens, on wood: the brand lockup centred, an optional
/// back action on a cream disc on the left and an optional [trailing] action. Screens that
/// hang the brand tag instead turn the lockup off with [showLockup].
class BrandHeader extends StatelessWidget {
  const BrandHeader({
    super.key,
    this.showBack = false,
    this.onBack,
    this.trailing,
    this.showLockup = true,
  });

  final bool showBack;
  final VoidCallback? onBack;
  final Widget? trailing;
  final bool showLockup;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: AppSizes.headerHeight,
      child: Stack(
        alignment: Alignment.center,
        children: [
          if (showLockup) const Entrance.pop(child: BrandLockup(scale: 0.8)),
          if (showBack)
            Positioned(
              left: AppSpacing.headerGutter,
              child: Entrance(
                offset: const Offset(-12, 0),
                child: WoodChip(child: AppBackButton(onPressed: onBack)),
              ),
            ),
          if (trailing != null)
            Positioned(
              right: AppSpacing.headerGutter,
              child: Entrance(offset: const Offset(12, 0), child: trailing!),
            ),
        ],
      ),
    );
  }
}
