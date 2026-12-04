import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';

/// Shows one tab's navigator at a time while keeping the others alive (their scroll
/// position and state survive). Switching fades the new tab in with a small lift.
/// Hidden tabs stop their animations and ignore taps.
class TabSwitcher extends StatelessWidget {
  const TabSwitcher({super.key, required this.index, required this.children});

  final int index;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Stack(
      children: [
        for (final (i, child) in children.indexed)
          _TabLayer(active: i == index, animate: !reduceMotion, child: child),
      ],
    );
  }
}

class _TabLayer extends StatelessWidget {
  const _TabLayer({required this.active, required this.animate, required this.child});

  final bool active;
  final bool animate;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final duration = animate ? AppMotion.medium : Duration.zero;
    // The fade itself must keep ticking; only the tab's own content is paused when hidden.
    return IgnorePointer(
      ignoring: !active,
      child: AnimatedOpacity(
        opacity: active ? 1 : 0,
        duration: duration,
        curve: AppMotion.decelerate,
        child: AnimatedSlide(
          offset: active ? Offset.zero : const Offset(0, 0.015),
          duration: duration,
          curve: AppMotion.emphasized,
          child: TickerMode(
            enabled: active,
            child: ExcludeSemantics(excluding: !active, child: child),
          ),
        ),
      ),
    );
  }
}
