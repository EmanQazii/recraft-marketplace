import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// Figma "ReCraft / Category tile": an 80 px terracotta tile with hand-drawn art and a
/// label. Selected tiles get an olive outline.
class CategoryTile extends StatelessWidget {
  const CategoryTile({
    super.key,
    required this.label,
    required this.art,
    required this.onTap,
    this.selected = false,
  });

  final String label;

  /// SVG asset path.
  final String art;
  final VoidCallback onTap;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Semantics(
      button: true,
      selected: selected,
      label: label,
      excludeSemantics: true,
      child: PressScale(
        pressedScale: 0.93,
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            borderRadius: BorderRadius.circular(AppRadii.field),
            onTap: onTap,
            child: SizedBox(
              width: 76,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(2, 4, 2, 4),
                child: Column(
                  children: [
                    AnimatedContainer(
                      duration: AppMotion.medium,
                      curve: AppMotion.emphasized,
                      width: 56,
                      height: 56,
                      padding: const EdgeInsets.all(5),
                      decoration: BoxDecoration(
                        color: selected ? palette.timberTint : Colors.transparent,
                        borderRadius: BorderRadius.circular(AppRadii.md),
                      ),
                      child: SvgPicture.asset(art, width: 46, height: 46),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      label,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: context.type.label.copyWith(
                        fontSize: 12,
                        height: 16 / 12,
                        fontWeight: selected ? FontWeight.w700 : FontWeight.w600,
                        color: selected ? palette.onTimberTint : palette.textStrong,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
