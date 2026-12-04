/// Spacing scale. Use these instead of raw numbers in layouts.
abstract final class AppSpacing {
  static const xxs = 4.0;
  static const xs = 8.0;
  static const sm = 12.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
  static const xxl = 48.0;

  /// Side margin of entry screens (welcome, auth).
  static const screenGutter = 36.0;
}

abstract final class AppRadii {
  static const sm = 8.0;
  static const md = 16.0;

  /// Fully rounded 48 px actions.
  static const pill = 24.0;
}

abstract final class AppSizes {
  static const buttonHeight = 48.0;
  static const outlineWidth = 1.25;

  /// Widest a content column grows on tablets.
  static const maxContentWidth = 440.0;
}
