import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/tokens/app_dimens.dart';
import '../brand/brand_lockup.dart';
import '../navigation/app_back_button.dart';

/// The row at the top of entry screens (Figma "Branding and back navigation"): the brand
/// lockup centred, an optional back action on the left and an optional [trailing] action.
class BrandHeader extends StatelessWidget {
  const BrandHeader({super.key, this.showBack = false, this.onBack, this.trailing});

  final bool showBack;
  final VoidCallback? onBack;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: AppSizes.headerHeight,
      child: Stack(
        alignment: Alignment.center,
        children: [
          const Entrance.pop(child: BrandLockup()),
          if (showBack)
            Positioned(
              left: AppSpacing.headerGutter,
              child: Entrance(
                offset: const Offset(-12, 0),
                child: AppBackButton(onPressed: onBack),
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
