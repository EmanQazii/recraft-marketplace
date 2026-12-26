import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

enum SelectionShape {
  /// Checkbox: one of many may be chosen.
  square,

  /// Radio: exactly one is chosen.
  circle,
}

/// The 22 px control drawn inside checkboxes and choice cards. Selecting it fills it with
/// the brand colour and draws the tick (or dot) in, with a small spring.
class SelectionMark extends StatelessWidget {
  const SelectionMark({
    super.key,
    required this.selected,
    this.shape = SelectionShape.square,
    this.error = false,
  });

  final bool selected;
  final SelectionShape shape;

  /// Outline in the error colour (an unticked required box after submit).
  final bool error;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final outline = error ? palette.danger : palette.primary;
    final isCircle = shape == SelectionShape.circle;
    return TweenAnimationBuilder<double>(
      tween: Tween(end: selected ? 1 : 0),
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      builder: (context, t, _) => Transform.scale(
        // A quick squash as it changes state.
        scale: 1 - 0.12 * (1 - (2 * t - 1).abs()),
        child: Container(
          width: AppSizes.checkbox,
          height: AppSizes.checkbox,
          decoration: BoxDecoration(
            color: Color.lerp(palette.well, palette.primary, t),
            shape: isCircle ? BoxShape.circle : BoxShape.rectangle,
            borderRadius: isCircle ? null : BorderRadius.circular(AppRadii.xs),
            border: Border.all(
              color: Color.lerp(
                error ? outline : palette.textSubtle.withValues(alpha: 0.55),
                palette.primary,
                t,
              )!,
              width: 1.5,
            ),
          ),
          child: CustomPaint(
            painter: isCircle
                ? _DotPainter(t, palette.onPrimary)
                : _TickPainter(t, palette.onPrimary),
          ),
        ),
      ),
    );
  }
}

/// Draws the tick progressively, so it looks hand-drawn as it appears.
class _TickPainter extends CustomPainter {
  _TickPainter(this.progress, this.color);

  final double progress;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    if (progress <= 0) return;
    final path = Path()
      ..moveTo(size.width * 0.24, size.height * 0.52)
      ..lineTo(size.width * 0.43, size.height * 0.70)
      ..lineTo(size.width * 0.76, size.height * 0.32);
    final metric = path.computeMetrics().first;
    canvas.drawPath(
      metric.extractPath(0, metric.length * progress.clamp(0, 1)),
      Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(_TickPainter old) => old.progress != progress || old.color != color;
}

class _DotPainter extends CustomPainter {
  _DotPainter(this.progress, this.color);

  final double progress;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    if (progress <= 0) return;
    canvas.drawCircle(
      size.center(Offset.zero),
      size.width * 0.2 * progress.clamp(0, 1),
      Paint()..color = color,
    );
  }

  @override
  bool shouldRepaint(_DotPainter old) => old.progress != progress || old.color != color;
}
