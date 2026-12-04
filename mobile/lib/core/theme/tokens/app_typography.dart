import 'package:flutter/material.dart';

/// Font families bundled in pubspec.yaml.
abstract final class AppFonts {
  static const body = 'Roboto';
  static const display = 'RobotoCondensed';
}

/// Text styles by role, without colour. Colour comes from the palette when the theme is
/// built, so the same type scale works with any palette.
@immutable
class AppTypography extends ThemeExtension<AppTypography> {
  const AppTypography({
    required this.display,
    required this.brand,
    required this.body,
    required this.label,
    required this.caption,
  });

  /// Sizes from ReCraft V1.0 (Figma variables size/13 to size/28, display 40/44).
  static const recraft = AppTypography(
    display: TextStyle(
      fontFamily: AppFonts.display,
      fontWeight: FontWeight.w700,
      fontSize: 40,
      height: 44 / 40,
      letterSpacing: -0.4,
    ),
    brand: TextStyle(fontFamily: AppFonts.body, fontWeight: FontWeight.w700, fontSize: 28),
    body: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 15,
      height: 22 / 15,
    ),
    label: TextStyle(fontFamily: AppFonts.body, fontWeight: FontWeight.w500, fontSize: 14),
    caption: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 13,
      height: 18 / 13,
      letterSpacing: 0.6,
    ),
  );

  /// Screen headlines.
  final TextStyle display;

  /// The ReCraft wordmark.
  final TextStyle brand;
  final TextStyle body;

  /// Button labels.
  final TextStyle label;
  final TextStyle caption;

  @override
  AppTypography copyWith({
    TextStyle? display,
    TextStyle? brand,
    TextStyle? body,
    TextStyle? label,
    TextStyle? caption,
  }) {
    return AppTypography(
      display: display ?? this.display,
      brand: brand ?? this.brand,
      body: body ?? this.body,
      label: label ?? this.label,
      caption: caption ?? this.caption,
    );
  }

  @override
  AppTypography lerp(AppTypography? other, double t) {
    if (other == null) return this;
    return AppTypography(
      display: TextStyle.lerp(display, other.display, t)!,
      brand: TextStyle.lerp(brand, other.brand, t)!,
      body: TextStyle.lerp(body, other.body, t)!,
      label: TextStyle.lerp(label, other.label, t)!,
      caption: TextStyle.lerp(caption, other.caption, t)!,
    );
  }
}
