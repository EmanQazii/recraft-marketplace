import 'package:flutter/painting.dart';

/// Spacing scale. Use these instead of raw numbers in layouts.
abstract final class AppSpacing {
  static const xxs = 4.0;
  static const xs = 8.0;
  static const sm = 12.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
  static const xxl = 48.0;

  /// Side margin of entry screens (welcome, auth, onboarding).
  static const screenGutter = 24.0;

  /// Side margin of the header row (back action).
  static const headerGutter = 16.0;

  /// Side margin of in-app screens (tabs, settings).
  static const pageGutter = 20.0;

  /// Inner padding of cards.
  static const card = 16.0;
}

/// Corner radii. Different kinds of component get different proportions: chips are fully
/// round, buttons and fields share 14, cards are softer at 20 and sheets softer still.
abstract final class AppRadii {
  static const xs = 6.0;
  static const sm = 8.0;

  /// Inputs, buttons and choice cards.
  static const field = 14.0;
  static const button = 14.0;
  static const md = 16.0;

  /// Cards in the app (Studio, settings groups, listings).
  static const card = 20.0;
  static const lg = 24.0;

  /// Bottom sheets and the cream sheet over wood.
  static const sheet = 28.0;

  /// Fully rounded chips, badges and tags.
  static const pill = 999.0;
}

/// Soft elevation. Surfaces are told apart by tone first; these shadows only lift what
/// floats (the search bar, cards on the ground, sheets over wood).
abstract final class AppShadows {
  /// Cards resting on the cream ground.
  static const soft = [BoxShadow(color: Color(0x0F302F26), blurRadius: 2, offset: Offset(0, 1))];

  /// The search bar and other light wells that should read as raised.
  static const raised = [
    BoxShadow(color: Color(0x12302F26), blurRadius: 2, offset: Offset(0, 1)),
    BoxShadow(color: Color(0x0D302F26), blurRadius: 16, offset: Offset(0, 6)),
  ];

  /// The selected marketplace tag and other small floating pieces.
  static const lifted = [BoxShadow(color: Color(0x2E302F26), blurRadius: 6, offset: Offset(0, 2))];

  /// A sheet laid over wood or over the bottom of a screen.
  static const sheet = [
    BoxShadow(color: Color(0x2E5A3A1E), blurRadius: 28, offset: Offset(0, -10)),
  ];
}

abstract final class AppSizes {
  static const buttonHeight = 52.0;
  static const outlineWidth = 1.25;

  /// Width of the rare border that is kept; focused fields use [focusWidth].
  static const borderWidth = 1.0;
  static const focusWidth = 2.0;

  /// Smallest comfortable touch target.
  static const tapTarget = 44.0;
  static const icon = 24.0;
  static const fieldHeight = 52.0;
  static const checkbox = 22.0;

  /// Height of chips and filter pills.
  static const chipHeight = 36.0;

  /// Height of the brand and back-action row at the top of entry screens.
  static const headerHeight = 48.0;

  /// Bar of an inner screen (back, title) and of a tab (big title, action).
  static const appBarHeight = 56.0;
  static const tabBarHeight = 64.0;

  /// Bottom navigation, without the system gesture area.
  static const navigationHeight = 56.0;

  /// Widest a content column grows on tablets.
  static const maxContentWidth = 440.0;
}
