import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';

/// "Qty − 1 +": two 36 px buttons around a count that rolls up or down as it changes.
/// The buttons disable at [min] and [max].
class QuantityStepper extends StatelessWidget {
  const QuantityStepper({
    super.key,
    required this.value,
    required this.onChanged,
    this.min = 1,
    this.max = 999,
  });

  final int value;
  final ValueChanged<int> onChanged;
  final int min;
  final int max;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    Widget button(IconData icon, String label, int? next) => Semantics(
      button: true,
      label: label,
      child: Material(
        color: next == null ? palette.highlight.withValues(alpha: 0.5) : palette.highlight,
        borderRadius: BorderRadius.circular(10),
        child: InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: next == null
              ? null
              : () {
                  HapticFeedback.selectionClick();
                  onChanged(next);
                },
          child: SizedBox.square(
            dimension: 36,
            child: Icon(
              icon,
              size: 18,
              color: next == null ? palette.textSubtle.withValues(alpha: 0.5) : palette.textStrong,
            ),
          ),
        ),
      ),
    );
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        button(Icons.remove_rounded, 'Fewer', value > min ? value - 1 : null),
        SizedBox(
          width: 36,
          child: AnimatedSwitcher(
            duration: AppMotion.fast,
            transitionBuilder: (child, animation) => FadeTransition(
              opacity: animation,
              child: ScaleTransition(scale: animation, child: child),
            ),
            child: Text(
              '$value',
              key: ValueKey(value),
              textAlign: TextAlign.center,
              style: context.type.label.copyWith(fontSize: 15, color: palette.textStrong),
            ),
          ),
        ),
        button(Icons.add_rounded, 'More', value < max ? value + 1 : null),
      ],
    );
  }
}
