import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../constants/app_strings.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../brand/brand_lockup.dart';

/// How a piece of wood is cut, which sets the plank sizes.
enum WoodCut {
  /// Full-screen light-oak planks (welcome, auth and onboarding backgrounds).
  planks,

  /// One wide plank, for headers and bands.
  band,

  /// A single small board, for tiles, shelves and chips.
  chip,
}

const _oak = [
  Color(0xFFDDBF92),
  Color(0xFFD5B485),
  Color(0xFFE0C49A),
  Color(0xFFD8B98B),
  Color(0xFFDBBC8E),
];
const _grain = Color(0xFF6E4420);
const _seam = Color(0xFF7A4E28);
const _shine = Color(0xFFFFF6E6);

/// Paints light-oak planks with grain, the odd knot and end joints, from a fixed [seed] so
/// the same screen always shows the same wood.
class WoodPainter extends CustomPainter {
  const WoodPainter({this.cut = WoodCut.planks, this.seed = 7});

  final WoodCut cut;
  final int seed;

  @override
  void paint(Canvas canvas, Size size) {
    final rnd = math.Random(seed);
    canvas.save();
    canvas.clipRect(Offset.zero & size);
    if (cut == WoodCut.chip) {
      canvas.drawRect(Offset.zero & size, Paint()..color = const Color(0xFFD9BA8C));
      _grainLines(
        canvas,
        rnd,
        Rect.fromLTWH(-10, 4, size.width + 20, size.height - 8),
        13,
        5,
        knot: true,
      );
    } else {
      final (lo, hi) = cut == WoodCut.band ? (size.height, size.height) : (96.0, 138.0);
      var y = 0.0;
      var i = 0;
      while (y < size.height) {
        var h = lo + rnd.nextDouble() * (hi - lo);
        if (size.height - (y + h) < lo * 0.6) h = size.height - y;
        canvas.drawRect(Rect.fromLTWH(0, y, size.width, h), Paint()..color = _oak[i % _oak.length]);
        _grainLines(
          canvas,
          rnd,
          Rect.fromLTWH(-10, y + 3, size.width + 20, h - 6),
          math.max(6, h ~/ 11),
          h * 0.05,
          knot: rnd.nextDouble() < 0.45,
        );
        if (cut == WoodCut.planks && rnd.nextDouble() < 0.5) {
          final x = (0.2 + rnd.nextDouble() * 0.6) * size.width;
          canvas
            ..drawLine(Offset(x, y), Offset(x, y + h), _line(_seam, 0.42, 1.4))
            ..drawLine(Offset(x + 1.6, y), Offset(x + 1.6, y + h), _line(_shine, 0.28, 1));
        }
        if (y + h < size.height) {
          canvas
            ..drawLine(
              Offset(0, y + h - 0.8),
              Offset(size.width, y + h - 0.8),
              _line(_seam, 0.45, 1.6),
            )
            ..drawLine(
              Offset(0, y + h + 0.9),
              Offset(size.width, y + h + 0.9),
              _line(_shine, 0.3, 1),
            );
        }
        y += h;
        i++;
      }
    }
    canvas.restore();
  }

  static Paint _line(Color color, double opacity, double width) => Paint()
    ..color = color.withValues(alpha: opacity)
    ..strokeWidth = width
    ..style = PaintingStyle.stroke;

  void _grainLines(
    Canvas canvas,
    math.Random rnd,
    Rect box,
    int count,
    double amp, {
    bool knot = false,
  }) {
    final knots = [
      if (knot)
        (
          box.left + (0.15 + rnd.nextDouble() * 0.7) * box.width,
          box.top + (0.3 + rnd.nextDouble() * 0.4) * box.height,
          7 + rnd.nextDouble() * 6,
        ),
    ];
    for (var k = 0; k < count; k++) {
      final base =
          box.top +
          box.height * (k + 0.5) / count +
          (rnd.nextDouble() - 0.5) * box.height / (count * 1.5);
      final phase = rnd.nextDouble() * 6.3;
      final f = 0.004 + rnd.nextDouble() * 0.007;
      final a = amp * (0.4 + rnd.nextDouble() * 0.8);
      final path = Path();
      final steps = box.width ~/ 12 + 2;
      for (var i = 0; i < steps; i++) {
        final x = box.left + i * box.width / (steps - 1);
        var y = base + a * math.sin(x * f + phase) + 0.6 * a * math.sin(x * f * 2.7 + phase * 1.7);
        for (final (kx, ky, kr) in knots) {
          final d = math.sqrt(math.pow((x - kx) / 2.4, 2) + math.pow(y - ky, 2));
          if (d < kr * 3.2) y += (kr * 3.2 - d) * 0.55 * (y >= ky ? 1 : -1);
        }
        i == 0 ? path.moveTo(x, y) : path.lineTo(x, y);
      }
      canvas.drawPath(
        path,
        _line(_grain, 0.08 + rnd.nextDouble() * 0.12, 0.6 + rnd.nextDouble() * 0.9)
          ..strokeCap = StrokeCap.round,
      );
    }
    for (final (kx, ky, kr) in knots) {
      for (final (j, r) in [kr, kr * 0.7, kr * 0.42].indexed) {
        canvas.drawOval(
          Rect.fromCenter(center: Offset(kx, ky), width: r * 3.4, height: r * 1.24),
          _line(_grain, 0.16 + 0.06 * j, 1),
        );
      }
      canvas.drawOval(
        Rect.fromCenter(center: Offset(kx, ky), width: kr, height: kr * 0.4),
        Paint()..color = _grain.withValues(alpha: 0.22),
      );
    }
  }

  @override
  bool shouldRepaint(WoodPainter old) => old.cut != cut || old.seed != seed;
}

/// A light-oak wood surface: the background of the welcome, auth and onboarding screens,
/// and the small wood objects elsewhere (shelves, tiles).
class WoodSurface extends StatelessWidget {
  const WoodSurface({
    super.key,
    this.cut = WoodCut.planks,
    this.seed = 7,
    this.borderRadius = BorderRadius.zero,
    this.child,
  });

  final WoodCut cut;
  final int seed;
  final BorderRadius borderRadius;
  final Widget? child;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: borderRadius,
      child: RepaintBoundary(
        child: CustomPaint(
          painter: WoodPainter(cut: cut, seed: seed),
          child: child,
        ),
      ),
    );
  }
}

/// The cream sheet laid over wood, with softly rounded top corners and a warm shadow.
class WoodSheet extends StatelessWidget {
  const WoodSheet({super.key, required this.child, this.padding = EdgeInsets.zero});

  final Widget child;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: BoxDecoration(
        color: context.palette.sheet,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(32)),
        boxShadow: AppShadows.sheet,
      ),
      child: Padding(padding: padding, child: child),
    );
  }
}

/// The brand tag that hangs from the top edge on wood screens: a cream tag with clipped top
/// corners and a punched hole, on a length of twine, swaying gently. It carries
/// the ReCraft logo and, when [promise] is on, the brand promise.
class BrandTag extends StatefulWidget {
  const BrandTag({super.key, this.width = 150, this.twine = 34, this.promise = false});

  final double width;

  /// Length of the twine above the tag.
  final double twine;
  final bool promise;

  @override
  State<BrandTag> createState() => _BrandTagState();
}

class _BrandTagState extends State<BrandTag> with SingleTickerProviderStateMixin {
  late final _sway = AnimationController(vsync: this, duration: const Duration(milliseconds: 4500));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _sway.stop();
      _sway.value = 0.5;
    } else if (!_sway.isAnimating) {
      _sway.repeat(reverse: true);
    }
  }

  @override
  void dispose() {
    _sway.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final tag = Container(
      width: widget.width,
      padding: const EdgeInsets.fromLTRB(14, 26, 14, 14),
      decoration: ShapeDecoration(
        color: palette.sheet,
        shape: const _TagBorder(),
        shadows: const [BoxShadow(color: Color(0x405A3A1E), blurRadius: 10, offset: Offset(0, 4))],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const BrandLockup(scale: 0.62),
          if (widget.promise) ...[
            const SizedBox(height: 6),
            Text(
              AppStrings.brandPromise,
              textAlign: TextAlign.center,
              style: context.type.micro.copyWith(fontSize: 10, color: palette.burnt),
            ),
          ],
        ],
      ),
    );
    return AnimatedBuilder(
      animation: _sway,
      builder: (context, child) => Transform.rotate(
        alignment: Alignment.topCenter,
        angle: (Curves.easeInOut.transform(_sway.value) - 0.5) * 0.06,
        child: child,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // The twine runs down into the punched hole, so it shows through it.
          SizedBox(
            width: 2,
            height: widget.twine + 11,
            child: const DecoratedBox(decoration: BoxDecoration(color: Color(0xFF8C6A45))),
          ),
          Transform.translate(offset: const Offset(0, -11), child: tag),
        ],
      ),
    );
  }
}

/// A luggage-tag outline: square bottom, clipped top corners, and a punched hole near the
/// top where the twine is tied.
class _TagBorder extends ShapeBorder {
  const _TagBorder();

  static const _clip = 16.0;
  static const _hole = 4.5;

  @override
  EdgeInsetsGeometry get dimensions => EdgeInsets.zero;

  @override
  Path getInnerPath(Rect rect, {TextDirection? textDirection}) => getOuterPath(rect);

  @override
  Path getOuterPath(Rect rect, {TextDirection? textDirection}) {
    final outline = Path()
      ..moveTo(rect.left + _clip, rect.top)
      ..lineTo(rect.right - _clip, rect.top)
      ..lineTo(rect.right, rect.top + _clip)
      ..lineTo(rect.right, rect.bottom - 6)
      ..quadraticBezierTo(rect.right, rect.bottom, rect.right - 6, rect.bottom)
      ..lineTo(rect.left + 6, rect.bottom)
      ..quadraticBezierTo(rect.left, rect.bottom, rect.left, rect.bottom - 6)
      ..lineTo(rect.left, rect.top + _clip)
      ..close();
    final hole = Path()
      ..addOval(Rect.fromCircle(center: Offset(rect.center.dx, rect.top + 11), radius: _hole));
    return Path.combine(PathOperation.difference, outline, hole);
  }

  @override
  void paint(Canvas canvas, Rect rect, {TextDirection? textDirection}) {
    canvas.drawCircle(
      Offset(rect.center.dx, rect.top + 11),
      _hole + 1.5,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5
        ..color = const Color(0xFFD9BA8C),
    );
  }

  @override
  ShapeBorder scale(double t) => this;
}

/// A cream disc or pill that lifts a control off the wood (back, Skip), so it reads on the
/// grain without an outline.
class WoodChip extends StatelessWidget {
  const WoodChip({super.key, required this.child, this.circle = true});

  final Widget child;

  /// A 44 px disc; otherwise a pill sized to [child].
  final bool circle;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: BoxDecoration(
        color: context.palette.surface.withValues(alpha: 0.92),
        borderRadius: BorderRadius.circular(AppRadii.pill),
        boxShadow: const [BoxShadow(color: Color(0x385A3A1E), blurRadius: 3, offset: Offset(0, 1))],
      ),
      child: circle
          ? SizedBox.square(
              dimension: AppSizes.tapTarget,
              child: Center(child: child),
            )
          : Padding(padding: const EdgeInsets.symmetric(horizontal: 6), child: child),
    );
  }
}
