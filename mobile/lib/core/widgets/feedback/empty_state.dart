import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// A centred message for empty lists, errors and screens still to come: an illustration
/// or icon that gently bobs, a title, a line of explanation and an optional action.
class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.title,
    required this.message,
    this.icon,
    this.art,
    this.action,
  });

  final String title;
  final String message;
  final IconData? icon;

  /// Illustration used instead of [icon].
  final Widget? art;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.xl, vertical: AppSpacing.lg),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Entrance.pop(
            child: IdleMotion(
              bob: 3,
              child:
                  art ??
                  Container(
                    width: 84,
                    height: 84,
                    decoration: BoxDecoration(color: palette.highlight, shape: BoxShape.circle),
                    child: Icon(
                      icon ?? Icons.auto_awesome_outlined,
                      size: 38,
                      color: palette.primary,
                    ),
                  ),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          Entrance(
            delay: AppMotion.stagger,
            child: Text(
              title,
              textAlign: TextAlign.center,
              style: type.headline.copyWith(color: palette.textStrong),
            ),
          ),
          const SizedBox(height: AppSpacing.xs),
          Entrance(
            delay: AppMotion.stagger * 2,
            child: Text(
              message,
              textAlign: TextAlign.center,
              style: type.bodySmall.copyWith(color: palette.textSubtle),
            ),
          ),
          if (action != null) ...[
            const SizedBox(height: AppSpacing.lg),
            Entrance(delay: AppMotion.stagger * 3, child: action!),
          ],
        ],
      ),
    );
  }
}
