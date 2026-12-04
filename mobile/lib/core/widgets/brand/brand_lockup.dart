import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../theme/theme_context.dart';

/// The handcrafted timber mark. The source PNG is a strip whose first tile is the mark, so
/// it is scaled to [size] height and clipped to that tile (as in Figma).
class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.size = 40});

  /// Height in logical pixels; width keeps the Figma ratio of 43 x 40.
  final double size;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size * 43 / 40,
      height: size,
      child: ClipRect(
        child: OverflowBox(
          alignment: Alignment.centerLeft,
          maxWidth: double.infinity,
          child: Image.asset(
            AppAssets.timberMarkSprite,
            height: size,
            fit: BoxFit.fitHeight,
            alignment: Alignment.centerLeft,
            filterQuality: FilterQuality.medium,
          ),
        ),
      ),
    );
  }
}

/// Mark and "ReCraft" wordmark side by side (Figma "ReCraft / Brand lockup").
class BrandLockup extends StatelessWidget {
  const BrandLockup({super.key, this.name = 'ReCraft', this.scale = 1});

  final String name;

  /// 1 is the Figma size (mark 40 px, wordmark 28 px).
  final double scale;

  @override
  Widget build(BuildContext context) {
    final type = context.type.brand;
    return Semantics(
      label: name,
      excludeSemantics: true,
      // Shrinks as a unit rather than overflowing on very narrow screens or large text.
      child: FittedBox(
        fit: BoxFit.scaleDown,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            BrandMark(size: 40 * scale),
            SizedBox(width: 10 * scale),
            Text(
              name,
              maxLines: 1,
              style: type.copyWith(
                color: context.palette.primary,
                fontSize: type.fontSize! * scale,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
