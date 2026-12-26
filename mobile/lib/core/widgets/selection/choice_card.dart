import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import 'selection_mark.dart';

/// Figma "ReCraft / Illustrated selection card": a full-width card with a 56 px
/// illustration, a title, a short description and a checkbox ([SelectionShape.square], many
/// may be chosen) or radio ([SelectionShape.circle], one is chosen).
///
/// Selecting it tints the card, thickens the outline, lifts the illustration a little and
/// draws the tick; pressing it sinks it slightly.
class ChoiceCard extends StatelessWidget {
  const ChoiceCard({
    super.key,
    required this.title,
    required this.description,
    required this.art,
    required this.selected,
    required this.onTap,
    this.shape = SelectionShape.square,
  });

  final String title;
  final String description;
  final Widget art;
  final bool selected;
  final VoidCallback onTap;
  final SelectionShape shape;

  static const _artSize = 56.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final radius = BorderRadius.circular(AppRadii.field);

    return Semantics(
      selected: selected,
      checked: selected,
      inMutuallyExclusiveGroup: shape == SelectionShape.circle,
      button: true,
      label: '$title. $description',
      excludeSemantics: true,
      child: PressScale(
        child: AnimatedContainer(
          duration: AppMotion.medium,
          curve: AppMotion.emphasized,
          decoration: BoxDecoration(
            color: selected ? palette.selection : palette.surface,
            borderRadius: radius,
            border: Border.all(
              color: selected ? palette.primary : Colors.transparent,
              width: AppSizes.focusWidth,
            ),
            boxShadow: [
              const BoxShadow(color: Color(0x0F302F26), blurRadius: 2, offset: Offset(0, 1)),
              BoxShadow(
                color: palette.primary.withValues(alpha: selected ? 0.12 : 0),
                blurRadius: 18,
                spreadRadius: -4,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Material(
            type: MaterialType.transparency,
            child: InkWell(
              onTap: onTap,
              borderRadius: radius,
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 88),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(11, 12, 12, 12),
                  child: Row(
                    children: [
                      AnimatedScale(
                        scale: selected ? 1.08 : 1,
                        duration: AppMotion.medium,
                        curve: AppMotion.spring,
                        child: SizedBox.square(dimension: _artSize, child: art),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(title, style: type.cardTitle.copyWith(color: palette.textStrong)),
                            const SizedBox(height: AppSpacing.xxs),
                            Text(description, style: type.micro.copyWith(color: palette.textMuted)),
                          ],
                        ),
                      ),
                      const SizedBox(width: AppSpacing.xs),
                      SelectionMark(selected: selected, shape: shape),
                    ],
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
