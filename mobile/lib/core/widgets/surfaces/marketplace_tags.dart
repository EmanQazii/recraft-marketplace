import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import 'textures.dart';

/// One marketplace in the Explore switcher: its label, drawing and signature texture.
class MarketplaceTag {
  const MarketplaceTag({
    required this.label,
    required this.art,
    required this.texture,
    required this.color,
    required this.tint,
    required this.onTint,
  });

  final String label;

  /// One of the app's drawings, shown in a small cream circle.
  final String art;
  final SurfaceTexture texture;

  /// Selected fill (the section's dark colour).
  final Color color;

  /// Unselected fill and its text colour.
  final Color tint;
  final Color onTint;
}

/// The Materials / Products / Craftsmen switcher: three oval tags, each in its section's
/// colour and texture. The selected tag is dark and textured with white text; the others
/// are light tints with the texture faintly showing.
class MarketplaceTags extends StatelessWidget {
  const MarketplaceTags({
    super.key,
    required this.tags,
    required this.selected,
    required this.onChanged,
  });

  final List<MarketplaceTag> tags;
  final int selected;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        for (final (i, tag) in tags.indexed) ...[
          if (i > 0) const SizedBox(width: 6),
          Expanded(
            child: _Tag(
              tag: tag,
              selected: i == selected,
              onTap: () {
                if (i == selected) return;
                HapticFeedback.selectionClick();
                onChanged(i);
              },
            ),
          ),
        ],
      ],
    );
  }
}

class _Tag extends StatelessWidget {
  const _Tag({required this.tag, required this.selected, required this.onTap});

  final MarketplaceTag tag;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final radius = BorderRadius.circular(AppRadii.pill);
    return Semantics(
      selected: selected,
      button: true,
      label: tag.label,
      excludeSemantics: true,
      child: PressScale(
        pressedScale: 0.95,
        child: AnimatedContainer(
          duration: AppMotion.medium,
          curve: AppMotion.emphasized,
          height: 44,
          decoration: BoxDecoration(
            borderRadius: radius,
            boxShadow: selected ? AppShadows.lifted : const [],
          ),
          child: TexturedFill(
            color: selected ? tag.color : tag.tint,
            texture: tag.texture,
            dark: selected,
            ink: tag.color,
            strength: selected ? 1 : 0.7,
            borderRadius: radius,
            child: Material(
              type: MaterialType.transparency,
              child: InkWell(
                borderRadius: radius,
                onTap: onTap,
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(7, 7, 10, 7),
                  child: Row(
                    children: [
                      Container(
                        width: 30,
                        height: 30,
                        padding: const EdgeInsets.all(4),
                        decoration: BoxDecoration(
                          color: palette.sheet.withValues(alpha: selected ? 1 : 0.85),
                          shape: BoxShape.circle,
                        ),
                        child: SvgPicture.asset(tag.art, fit: BoxFit.contain),
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: AnimatedDefaultTextStyle(
                          duration: AppMotion.fast,
                          style: context.type.label.copyWith(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: selected ? palette.onPrimary : tag.onTint,
                          ),
                          child: Text(tag.label, maxLines: 1, overflow: TextOverflow.ellipsis),
                        ),
                      ),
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
