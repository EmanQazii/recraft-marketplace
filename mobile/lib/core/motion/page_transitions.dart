import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'app_motion.dart';

/// Route transitions for go_router. Pick one per route in the router, so a screen never
/// decides how it is shown.
abstract final class PageTransitions {
  /// Cross-fade, for replacing one root screen with another (splash to welcome).
  static CustomTransitionPage<void> fade(GoRouterState state, Widget child) {
    return CustomTransitionPage<void>(
      key: state.pageKey,
      child: child,
      transitionDuration: AppMotion.slow,
      transitionsBuilder: (context, animation, secondary, child) => FadeTransition(
        opacity: CurvedAnimation(parent: animation, curve: AppMotion.decelerate),
        child: child,
      ),
    );
  }

  /// Fade with a short rise, for moving forward within a flow.
  static CustomTransitionPage<void> rise(GoRouterState state, Widget child) {
    return CustomTransitionPage<void>(
      key: state.pageKey,
      child: child,
      transitionDuration: AppMotion.medium,
      reverseTransitionDuration: AppMotion.medium,
      transitionsBuilder: (context, animation, secondary, child) {
        final curved = CurvedAnimation(parent: animation, curve: AppMotion.emphasized);
        return FadeTransition(
          opacity: curved,
          child: SlideTransition(
            position: Tween(begin: const Offset(0, 0.04), end: Offset.zero).animate(curved),
            child: child,
          ),
        );
      },
    );
  }

  /// Shared-axis step: the new screen slides in from the right while the old one slides a
  /// little left and fades, for numbered steps (onboarding, applications).
  static CustomTransitionPage<void> step(GoRouterState state, Widget child) {
    return CustomTransitionPage<void>(
      key: state.pageKey,
      child: child,
      transitionDuration: AppMotion.entrance,
      reverseTransitionDuration: AppMotion.medium,
      transitionsBuilder: (context, animation, secondary, child) {
        final incoming = CurvedAnimation(parent: animation, curve: AppMotion.emphasized);
        final outgoing = CurvedAnimation(parent: secondary, curve: AppMotion.emphasized);
        return SlideTransition(
          position: Tween(begin: const Offset(0.25, 0), end: Offset.zero).animate(incoming),
          child: FadeTransition(
            opacity: incoming,
            child: SlideTransition(
              position: Tween(begin: Offset.zero, end: const Offset(-0.12, 0)).animate(outgoing),
              child: FadeTransition(
                opacity: Tween(begin: 1.0, end: 0.0).animate(outgoing),
                child: child,
              ),
            ),
          ),
        );
      },
    );
  }
}
