import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'app_motion.dart';

/// A slow endless motion that keeps a still screen feeling alive: a gentle bob up and down,
/// a sway around [alignment], or both. Paused when the system asks for reduced motion.
class IdleMotion extends StatefulWidget {
  const IdleMotion({
    super.key,
    required this.child,
    this.period = const Duration(seconds: 4),
    this.bob = 4,
    this.swayDegrees = 0,
    this.alignment = Alignment.bottomCenter,
    this.phase = 0,
  });

  final Widget child;

  /// One full cycle.
  final Duration period;

  /// Vertical travel in logical pixels.
  final double bob;

  /// Rotation either side of rest, in degrees.
  final double swayDegrees;

  /// Pivot of the sway, e.g. the base of a plant.
  final Alignment alignment;

  /// Offset into the cycle (0 to 1), so neighbours don't move in step.
  final double phase;

  @override
  State<IdleMotion> createState() => _IdleMotionState();
}

class _IdleMotionState extends State<IdleMotion> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: widget.period,
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      child: widget.child,
      builder: (context, child) {
        final wave = math.sin(2 * math.pi * (_controller.value + widget.phase));
        final eased = AppMotion.gentle.transform((wave + 1) / 2) * 2 - 1;
        return Transform.translate(
          offset: Offset(0, -widget.bob * eased),
          child: Transform.rotate(
            angle: widget.swayDegrees * math.pi / 180 * eased,
            alignment: widget.alignment,
            child: child,
          ),
        );
      },
    );
  }
}
