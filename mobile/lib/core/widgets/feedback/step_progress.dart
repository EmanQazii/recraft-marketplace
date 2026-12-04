import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// Figma "ReCraft / Introduction progress": a pill for each step, the current one long and
/// filled, with "2 of 3" underneath. Pills stretch and fill as the step changes.
class StepProgress extends StatelessWidget {
  const StepProgress({super.key, required this.count, required this.index});

  final int count;

  /// Zero-based current step.
  final int index;

  static const _height = 6.0;
  static const _short = 8.0;
  static const _long = 24.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final label = '${index + 1} of $count';
    return Semantics(
      label: 'Step $label',
      excludeSemantics: true,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (var i = 0; i < count; i++) ...[
                if (i > 0) const SizedBox(width: AppSpacing.xs),
                AnimatedContainer(
                  duration: AppMotion.medium,
                  curve: AppMotion.emphasized,
                  width: i == index ? _long : _short,
                  height: _height,
                  decoration: BoxDecoration(
                    color: i == index ? palette.primary : Colors.transparent,
                    borderRadius: BorderRadius.circular(_height / 2),
                    border: Border.all(color: palette.primary),
                  ),
                ),
              ],
            ],
          ),
          const SizedBox(height: 13),
          AnimatedSwitcher(
            duration: AppMotion.fast,
            child: Text(
              label,
              key: ValueKey(index),
              style: context.type.note.copyWith(color: palette.primary),
            ),
          ),
        ],
      ),
    );
  }
}
