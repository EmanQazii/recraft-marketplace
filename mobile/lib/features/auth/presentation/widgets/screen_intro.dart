import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';

/// Headline and description at the top of an entry screen's sheet, set from the left like
/// the rest of the form, entering one after the other.
class ScreenIntro extends StatelessWidget {
  const ScreenIntro({
    super.key,
    required this.title,
    required this.body,
    this.large = false,
    this.compact = false,
    this.gap = AppSpacing.sm,
  });

  final String title;
  final String body;

  /// Use the display size (log in) instead of the title size.
  final bool large;

  /// Use the 14 px body size (onboarding choice screens).
  final bool compact;
  final double gap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Entrance(
          delay: AppMotion.staggered(1),
          child: Text(
            title,
            textAlign: TextAlign.start,
            style: (large ? type.display : type.title).copyWith(color: palette.textStrong),
          ),
        ),
        SizedBox(height: gap),
        Entrance(
          delay: AppMotion.staggered(2),
          child: Text(
            body,
            textAlign: TextAlign.start,
            style: (compact ? type.bodySmall : type.body).copyWith(color: palette.textMuted),
          ),
        ),
      ],
    );
  }
}
