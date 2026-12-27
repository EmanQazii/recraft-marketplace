import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';

/// A small terracotta count on an icon (unread messages, notifications). Pops in when the
/// count becomes non-zero and hides at zero; counts over 99 show "99+".
class CountBadge extends StatelessWidget {
  const CountBadge({super.key, required this.count, required this.child, this.ring});

  final int count;
  final Widget child;

  /// Colour of the thin ring that separates the badge from what is behind it.
  final Color? ring;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final label = count > 99 ? '99+' : '$count';
    return Stack(
      clipBehavior: Clip.none,
      children: [
        child,
        Positioned(
          top: -4,
          right: -8,
          child: AnimatedScale(
            scale: count > 0 ? 1 : 0,
            duration: AppMotion.medium,
            curve: count > 0 ? AppMotion.spring : AppMotion.decelerate,
            child: Container(
              constraints: const BoxConstraints(minWidth: 17, minHeight: 17),
              padding: const EdgeInsets.symmetric(horizontal: 4),
              decoration: BoxDecoration(
                color: palette.accent,
                borderRadius: BorderRadius.circular(9),
                border: Border.all(color: ring ?? palette.chrome, width: 1.5),
              ),
              alignment: Alignment.center,
              child: Text(
                label,
                style: context.type.navLabel.copyWith(
                  color: palette.onAccent,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  height: 1.2,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
