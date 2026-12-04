import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// A line icon from `assets/icons`, tinted from the palette so icons follow the theme.
class AppIcon extends StatelessWidget {
  const AppIcon(this.asset, {super.key, this.size = AppSizes.icon, this.color});

  final String asset;
  final double size;

  /// Defaults to the brand colour.
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return SvgPicture.asset(
      asset,
      width: size,
      height: size,
      colorFilter: ColorFilter.mode(color ?? context.palette.primary, BlendMode.srcIn),
    );
  }
}
