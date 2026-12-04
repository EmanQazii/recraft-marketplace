import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// A full-width rounded link with a chevron ("Edit Profile ›", "Open Seller Workspace ›").
/// [large] is the 16 px workspace entry; the default is the 14 px variant.
class PillLink extends StatelessWidget {
  const PillLink({
    super.key,
    required this.label,
    required this.onPressed,
    this.large = false,
    this.filled = true,
  });

  final String label;
  final VoidCallback onPressed;
  final bool large;

  /// Ivory fill (default) or cream like the surrounding card.
  final bool filled;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final radius = BorderRadius.circular(21);
    return PressScale(
      child: Material(
        color: filled ? palette.background : palette.field,
        shape: RoundedRectangleBorder(
          borderRadius: radius,
          side: BorderSide(color: palette.line),
        ),
        child: InkWell(
          borderRadius: radius,
          onTap: onPressed,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 41),
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: large ? 14 : 12, vertical: 9),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      label,
                      style: context.type.label.copyWith(
                        color: palette.primary,
                        fontWeight: FontWeight.w700,
                        fontSize: large ? 16 : 14,
                      ),
                    ),
                  ),
                  const SizedBox(width: AppSpacing.xs),
                  AppIcon(
                    AppAssets.iconChevronRight,
                    size: large ? 24 : 17,
                    color: palette.textStrong,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
