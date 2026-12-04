import 'dart:async';

import 'package:flutter/material.dart';

import 'app_motion.dart';

/// Plays once when first built: fades the child in while it slides from [offset] and grows
/// from [scale]. Combine with [AppMotion.staggered] for sequenced screens.
///
/// Respects the system "remove animations" setting: the child then appears at once.
class Entrance extends StatefulWidget {
  const Entrance({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.duration = AppMotion.entrance,
    this.curve = AppMotion.emphasized,
    this.offset = const Offset(0, 24),
    this.scale = 1,
  });

  /// Fade and grow without sliding, for focal elements such as logos.
  const Entrance.pop({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.duration = AppMotion.entrance,
    this.curve = AppMotion.spring,
    this.scale = 0.85,
  }) : offset = Offset.zero;

  final Widget child;
  final Duration delay;
  final Duration duration;
  final Curve curve;

  /// Start position relative to the final one, in logical pixels.
  final Offset offset;

  /// Start scale; 1 means no scaling.
  final double scale;

  @override
  State<Entrance> createState() => _EntranceState();
}

class _EntranceState extends State<Entrance> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: widget.duration,
  );
  late final Animation<double> _progress = CurvedAnimation(
    parent: _controller,
    curve: widget.curve,
  );
  Timer? _delay;
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    if (MediaQuery.disableAnimationsOf(context)) {
      _controller.value = 1;
    } else {
      _delay = Timer(widget.delay, _controller.forward);
    }
  }

  @override
  void dispose() {
    _delay?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _progress,
      child: widget.child,
      builder: (context, child) {
        final t = _progress.value;
        final remaining = 1 - t;
        return Opacity(
          opacity: _controller.value,
          child: Transform.translate(
            offset: widget.offset * remaining,
            child: Transform.scale(scale: widget.scale + (1 - widget.scale) * t, child: child),
          ),
        );
      },
    );
  }
}
