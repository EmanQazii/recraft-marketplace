import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../constants/app_assets.dart';
import '../../constants/app_strings.dart';

/// The ReCraft R mark: a timber plank beside an olive R with a terracotta leg.
class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.size = 40});

  /// Height in logical pixels; the width keeps the mark's 300 x 336 proportions.
  final double size;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: AppStrings.appName,
      image: true,
      excludeSemantics: true,
      child: SvgPicture.asset(AppAssets.recraftMark, height: size, width: size * 300 / 336),
    );
  }
}

/// The ReCraft wordmark on its own (charcoal "Re", terracotta "Craft"; cream and copper on
/// dark grounds), for screens that animate the mark and the name separately.
class BrandWordmark extends StatelessWidget {
  const BrandWordmark({super.key, this.height = 28, this.onDark = false});

  final double height;
  final bool onDark;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: AppStrings.appName,
      excludeSemantics: true,
      child: SvgPicture.asset(
        onDark ? AppAssets.recraftWordmarkOnDark : AppAssets.recraftWordmark,
        height: height,
        width: height * 994 / 194,
      ),
    );
  }
}

/// The R mark and the ReCraft wordmark side by side: the logo in headers and on the entry
/// screens.
class BrandLockup extends StatelessWidget {
  const BrandLockup({
    super.key,
    this.name = AppStrings.appName,
    this.scale = 1,
    this.onDark = false,
  });

  /// Read out by screen readers.
  final String name;

  /// 1 is the standard header size (40 px high).
  final double scale;

  /// Use the version drawn for dark grounds (cream and copper letters).
  final bool onDark;

  @override
  Widget build(BuildContext context) {
    final height = 40 * scale;
    return Semantics(
      label: name,
      excludeSemantics: true,
      // Shrinks as a unit rather than overflowing on very narrow screens.
      child: FittedBox(
        fit: BoxFit.scaleDown,
        child: SvgPicture.asset(
          onDark ? AppAssets.recraftLockupOnDark : AppAssets.recraftLockup,
          height: height,
          width: height * 1340 / 336,
        ),
      ),
    );
  }
}
