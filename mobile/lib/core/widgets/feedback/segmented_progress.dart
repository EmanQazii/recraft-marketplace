import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';

/// Figma "Application progress": "Step 2 of 4" with the step's name on the right, and a
/// bar segment per step: done in olive, the current one in terracotta, the rest in line
/// colour. Segments recolour as the step changes.
class SegmentedProgress extends StatelessWidget {
  const SegmentedProgress({super.key, required this.steps, required this.index});

  /// The steps' short names.
  final List<String> steps;

  /// Zero-based current step.
  final int index;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final label = 'Step ${index + 1} of ${steps.length}';
    return Semantics(
      label: '$label, ${steps[index]}',
      excludeSemantics: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  label,
                  style: type.note.copyWith(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: palette.primary,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              AnimatedSwitcher(
                duration: AppMotion.fast,
                child: Text(
                  steps[index],
                  key: ValueKey(index),
                  style: type.micro.copyWith(
                    fontWeight: FontWeight.w500,
                    color: palette.textSubtle,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 9),
          Row(
            children: [
              for (var i = 0; i < steps.length; i++) ...[
                if (i > 0) const SizedBox(width: 6),
                Expanded(
                  child: AnimatedContainer(
                    duration: AppMotion.medium,
                    curve: AppMotion.emphasized,
                    height: 4,
                    decoration: BoxDecoration(
                      color: i < index
                          ? palette.primary
                          : i == index
                          ? palette.accent
                          : palette.line,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}
