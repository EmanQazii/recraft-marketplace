import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../feedback/skeleton.dart';
import 'surface_card.dart';

/// Figma overview tile: a large count that counts up, an icon, and what it counts. A null
/// [count] shows a placeholder while it loads.
class StatTile extends StatelessWidget {
  const StatTile({
    super.key,
    required this.count,
    required this.label,
    required this.icon,
    required this.onTap,
  });

  final int? count;
  final String label;
  final IconData icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Semantics(
      button: true,
      label: '${count ?? ''} $label',
      child: PressScale(
        child: GestureDetector(
          onTap: onTap,
          child: SurfaceCard(
            radius: 15,
            padding: const EdgeInsets.fromLTRB(14, 11, 14, 11),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: count == null
                          ? const Align(
                              alignment: Alignment.centerLeft,
                              child: Skeleton(width: 28, height: 30, radius: 6),
                            )
                          : TweenAnimationBuilder<double>(
                              tween: Tween(begin: 0, end: count!.toDouble()),
                              duration: AppMotion.slow,
                              curve: AppMotion.emphasized,
                              builder: (context, v, _) => Text(
                                '${v.round()}',
                                style: type.price.copyWith(
                                  fontSize: 30,
                                  height: 36 / 30,
                                  color: palette.primary,
                                ),
                              ),
                            ),
                    ),
                    Icon(icon, size: 21, color: palette.textStrong),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.label.copyWith(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: palette.textStrong,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
