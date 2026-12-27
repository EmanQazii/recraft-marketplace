import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';

/// The sand disc with a tick that draws itself, or a cross when [success] is false. Used on
/// confirmation screens (request submitted, application submitted).
class ResultBadge extends StatelessWidget {
  const ResultBadge({super.key, required this.success});

  final bool success;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Entrance.pop(
      scale: 0.3,
      child: Container(
        width: 76,
        height: 76,
        decoration: BoxDecoration(
          color: success ? palette.successTint : palette.accentTint,
          shape: BoxShape.circle,
        ),
        child: TweenAnimationBuilder<double>(
          tween: Tween(begin: 0, end: 1),
          duration: AppMotion.slow,
          curve: const Interval(0.35, 1, curve: Curves.easeOutCubic),
          builder: (context, t, _) => CustomPaint(
            painter: _MarkPainter(
              progress: t,
              success: success,
              color: success ? palette.onSuccessTint : palette.onAccentTint,
            ),
          ),
        ),
      ),
    );
  }
}

class _MarkPainter extends CustomPainter {
  _MarkPainter({required this.progress, required this.success, required this.color});

  final double progress;
  final bool success;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.4
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final c = size.center(Offset.zero);
    canvas.drawCircle(c, size.width * 0.24, paint..strokeWidth = 1.8);
    paint.strokeWidth = 2.4;
    final path = success
        ? (Path()
            ..moveTo(c.dx - 7, c.dy)
            ..lineTo(c.dx - 2, c.dy + 5)
            ..lineTo(c.dx + 7, c.dy - 5))
        : (Path()
            ..moveTo(c.dx - 5, c.dy - 5)
            ..lineTo(c.dx + 5, c.dy + 5)
            ..moveTo(c.dx + 5, c.dy - 5)
            ..lineTo(c.dx - 5, c.dy + 5));
    for (final metric in path.computeMetrics()) {
      canvas.drawPath(metric.extractPath(0, metric.length * progress), paint);
    }
  }

  @override
  bool shouldRepaint(_MarkPainter old) => old.progress != progress;
}
