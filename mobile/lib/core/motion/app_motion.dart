import 'package:flutter/animation.dart';

/// Motion tokens. Screens choose a role ("entrance"), not raw milliseconds, so the feel of
/// the whole app can be tuned here.
abstract final class AppMotion {
  static const fast = Duration(milliseconds: 150);
  static const medium = Duration(milliseconds: 320);
  static const entrance = Duration(milliseconds: 560);
  static const slow = Duration(milliseconds: 900);

  /// Gap between items of a staggered entrance.
  static const stagger = Duration(milliseconds: 80);

  static const emphasized = Cubic(0.2, 0, 0, 1);
  static const decelerate = Curves.easeOutCubic;
  static const spring = Curves.easeOutBack;
  static const gentle = Curves.easeInOutSine;

  /// Delay of the [index]th item in a staggered group.
  static Duration staggered(int index, {Duration start = Duration.zero}) => start + stagger * index;
}
