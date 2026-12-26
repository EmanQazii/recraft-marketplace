import 'dart:math' as math;

import 'package:flutter/material.dart';

/// The three marketplace textures, painted rather than loaded, so they tile at any size,
/// follow the palette and cost no assets.
///
/// - [SurfaceTexture.grain]: wood grain, the materials signature.
/// - [SurfaceTexture.cane]: woven cane, the products signature.
/// - [SurfaceTexture.pegboard]: workshop pegboard, the craftsmen signature.
enum SurfaceTexture { grain, cane, pegboard }

/// Paints [texture] over its box. [dark] picks the version drawn on a dark fill (light
/// strands) instead of on a light tint (dark strands). [ink] is the strand colour on light
/// fills; dark fills always use white strands.
class TexturePainter extends CustomPainter {
  const TexturePainter({
    required this.texture,
    this.dark = false,
    this.ink = const Color(0xFF8A5A2B),
    this.strength = 1,
    this.seed = 7,
  });

  final SurfaceTexture texture;
  final bool dark;
  final Color ink;

  /// Scales every strand's opacity (1 = as designed).
  final double strength;
  final int seed;

  Color _tone(double opacity) =>
      (dark ? Colors.white : ink).withValues(alpha: (opacity * strength).clamp(0, 1));

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.clipRect(Offset.zero & size);
    switch (texture) {
      case SurfaceTexture.grain:
        _grain(canvas, size);
      case SurfaceTexture.cane:
        _cane(canvas, size);
      case SurfaceTexture.pegboard:
        _pegboard(canvas, size);
    }
    canvas.restore();
  }

  void _grain(Canvas canvas, Size size) {
    final rnd = math.Random(seed);
    const gap = 9.0;
    final stroke = Paint()
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;
    for (var y = gap / 2; y < size.height + gap; y += gap) {
      final phase = rnd.nextDouble() * math.pi * 2;
      final freq = 0.018 + rnd.nextDouble() * 0.02;
      final amp = 0.8 + rnd.nextDouble() * 1.8;
      final base = y + (rnd.nextDouble() - 0.5) * 3;
      final path = Path()..moveTo(0, base + amp * math.sin(phase));
      for (var x = 8.0; x <= size.width + 8; x += 8) {
        path.lineTo(
          x,
          base + amp * math.sin(x * freq + phase) + 0.5 * amp * math.sin(x * freq * 2.7),
        );
      }
      stroke
        ..color = _tone(dark ? 0.07 + rnd.nextDouble() * 0.05 : 0.08 + rnd.nextDouble() * 0.06)
        ..strokeWidth = 0.7 + rnd.nextDouble() * 0.7;
      canvas.drawPath(path, stroke);
    }
  }

  void _cane(Canvas canvas, Size size) {
    const tile = 16.0;
    final strand = Paint()
      ..style = PaintingStyle.stroke
      ..color = _tone(dark ? 0.09 : 0.11)
      ..strokeWidth = 0.9;
    final ring = Paint()
      ..style = PaintingStyle.stroke
      ..color = _tone(dark ? 0.09 : 0.11)
      ..strokeWidth = 0.7;
    final hole = Paint()
      ..color = (dark ? const Color(0xFF3A160A) : ink).withValues(
        alpha: (dark ? 0.18 : 0.06) * strength,
      );
    // The octagon of one cell, relative to its top-left corner.
    final octagon = Path()
      ..moveTo(12.07, 9.68)
      ..lineTo(9.68, 12.07)
      ..lineTo(6.32, 12.07)
      ..lineTo(3.93, 9.68)
      ..lineTo(3.93, 6.32)
      ..lineTo(6.32, 3.93)
      ..lineTo(9.68, 3.93)
      ..lineTo(12.07, 6.32)
      ..close();
    for (var y = 0.0; y < size.height; y += tile) {
      for (var x = 0.0; x < size.width; x += tile) {
        canvas.drawLine(Offset(x, y), Offset(x + tile, y + tile), strand);
        canvas.drawLine(Offset(x + tile, y), Offset(x, y + tile), strand);
        final cell = octagon.shift(Offset(x, y));
        canvas
          ..drawPath(cell, hole)
          ..drawPath(cell, ring);
      }
    }
  }

  void _pegboard(Canvas canvas, Size size) {
    const tile = 18.0;
    final hole = Paint()..color = dark ? const Color(0x38000000) : _tone(0.13);
    final rim = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.8
      ..color = dark ? Colors.white.withValues(alpha: 0.10 * strength) : Colors.transparent;
    for (var y = tile / 2; y < size.height + tile; y += tile) {
      for (var x = tile / 2; x < size.width + tile; x += tile) {
        canvas.drawCircle(Offset(x, y), 2.1, hole);
        if (dark) {
          // A faint lit lower rim, so the holes read as punched into the board.
          canvas.drawArc(
            Rect.fromCircle(center: Offset(x, y + 0.6), radius: 2.1),
            0.3,
            2.5,
            false,
            rim,
          );
        }
      }
    }
  }

  @override
  bool shouldRepaint(TexturePainter old) =>
      old.texture != texture ||
      old.dark != dark ||
      old.ink != ink ||
      old.strength != strength ||
      old.seed != seed;
}

/// A colour fill with a texture painted over it, clipped to [borderRadius].
class TexturedFill extends StatelessWidget {
  const TexturedFill({
    super.key,
    required this.color,
    required this.texture,
    this.dark = false,
    this.ink = const Color(0xFF8A5A2B),
    this.strength = 1,
    this.borderRadius = BorderRadius.zero,
    this.child,
  });

  final Color color;
  final SurfaceTexture texture;
  final bool dark;
  final Color ink;
  final double strength;
  final BorderRadius borderRadius;
  final Widget? child;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: borderRadius,
      child: DecoratedBox(
        decoration: BoxDecoration(color: color),
        child: CustomPaint(
          painter: TexturePainter(texture: texture, dark: dark, ink: ink, strength: strength),
          child: child,
        ),
      ),
    );
  }
}
