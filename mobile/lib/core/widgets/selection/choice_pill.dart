import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../../theme/tokens/app_palette.dart';

/// Which marketplace family a chip belongs to. Each section has its own chip colours, so a
/// row of chips already says whether it filters materials, products or craftsmen.
enum ChipTone {
  /// Dark olive when on, tonal cream when off (sort options, general filters).
  neutral,

  /// Materials: timber brown on, timber tint off.
  timber,

  /// Products: terracotta on, terracotta tint off.
  terracotta,

  /// Craftsmen: dark olive on, olive tint off, with squarer corners.
  olive,
}

/// A 36 px filter chip with a fill and no outline. Used for sub-categories, filter options
/// and sort choices.
class ChoicePill extends StatelessWidget {
  const ChoicePill({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
    this.tone = ChipTone.neutral,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;
  final ChipTone tone;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final (on, off, onText, offText) = chipColors(palette, tone);
    final radius = BorderRadius.circular(tone == ChipTone.olive ? 10 : AppRadii.pill);
    return Semantics(
      selected: selected,
      button: true,
      child: PressScale(
        pressedScale: 0.94,
        child: AnimatedContainer(
          duration: AppMotion.medium,
          curve: AppMotion.emphasized,
          constraints: const BoxConstraints(minHeight: AppSizes.chipHeight),
          decoration: BoxDecoration(color: selected ? on : off, borderRadius: radius),
          child: Material(
            type: MaterialType.transparency,
            child: InkWell(
              borderRadius: radius,
              onTap: onTap,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                child: Center(
                  widthFactor: 1,
                  heightFactor: 1,
                  child: AnimatedDefaultTextStyle(
                    duration: AppMotion.fast,
                    style: context.type.label.copyWith(
                      fontSize: 13,
                      height: 18 / 13,
                      color: selected ? onText : offText,
                    ),
                    child: Text(label),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Selected fill, unselected fill, selected text and unselected text for a chip [tone].
(Color, Color, Color, Color) chipColors(AppPalette palette, ChipTone tone) => switch (tone) {
  ChipTone.neutral => (palette.primaryDeep, palette.tonal, palette.onPrimary, palette.textStrong),
  ChipTone.timber => (palette.timber, palette.timberTint, palette.onPrimary, palette.onTimberTint),
  ChipTone.terracotta => (
    palette.accent,
    palette.accentTint,
    palette.onAccent,
    palette.onAccentTint,
  ),
  ChipTone.olive => (
    palette.primaryDeep,
    palette.selection,
    palette.onPrimary,
    palette.primaryDeep,
  ),
};
