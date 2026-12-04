import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';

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
          color: palette.accent,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
            side: selected ? BorderSide(color: palette.primary, width: 1.5) : BorderSide.none,
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: onTap,
            child: SizedBox(
              width: 80,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(4, 10, 4, 10),
                child: Column(
                  children: [
                    SvgPicture.asset(art, width: 52, height: 52),
                    const SizedBox(height: 6),
                    Text(
                      label,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: context.type.label.copyWith(
                        fontSize: 12,
                        height: 1.2,
                        color: palette.onAccent,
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
