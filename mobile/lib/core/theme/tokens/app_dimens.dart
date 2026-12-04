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
  static const screenGutter = 36.0;

  /// Side margin of the header row (back action).
  static const headerGutter = 16.0;

  /// Side margin of in-app screens (tabs, settings).
  static const pageGutter = 20.0;

  /// Inner padding of cards.
  static const card = 15.0;
}

abstract final class AppRadii {
  static const xs = 5.0;
  static const sm = 8.0;

  /// Inputs and choice cards.
  static const field = 14.0;
  static const md = 16.0;

  /// Cards in the app (Studio, settings groups).
  static const card = 15.0;
  static const lg = 24.0;

  /// Fully rounded 48 px actions.
  static const pill = 24.0;
}

abstract final class AppSizes {
  static const buttonHeight = 48.0;
  static const outlineWidth = 1.25;

  /// Width of an input or card border; focused borders use [focusWidth].
  static const borderWidth = 1.0;
  static const focusWidth = 1.8;

  /// Smallest comfortable touch target (Figma: "44px target").
  static const tapTarget = 44.0;
  static const icon = 24.0;
  static const fieldHeight = 52.0;
  static const checkbox = 22.0;

  /// Height of the brand and back-action row at the top of entry screens.
  static const headerHeight = 48.0;

  /// Olive bar of an inner screen (back, title) and of a tab (big title, action).
  static const appBarHeight = 56.0;
  static const tabBarHeight = 69.0;

  /// Bottom navigation, without the system gesture area.
  static const navigationHeight = 62.0;

  /// Widest a content column grows on tablets.
  static const maxContentWidth = 440.0;
}
