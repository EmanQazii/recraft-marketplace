import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// The app's card: a borderless cream surface lifted off the ground by a soft shadow
/// (Studio workspaces, profile header, form sections).
class SurfaceCard extends StatelessWidget {
  const SurfaceCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(AppSpacing.card),
    this.radius = AppRadii.card,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      width: double.infinity,
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(radius),
        boxShadow: AppShadows.soft,
      ),
      child: Padding(padding: padding, child: child),
    );
  }
}
