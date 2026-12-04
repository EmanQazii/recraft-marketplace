import 'package:flutter/material.dart';

/// Every colour the app uses, by role. Widgets read roles ("accent"), never hex values,
/// so a new theme is one new [AppPalette] instance.
@immutable
class AppPalette extends ThemeExtension<AppPalette> {
  const AppPalette({
    required this.brightness,
    required this.background,
    required this.surface,
    required this.primary,
    required this.onPrimary,
    required this.accent,
    required this.onAccent,
    required this.textStrong,
    required this.textMuted,
    required this.outline,
  });

  /// ReCraft V1.0 (Figma): warm ivory paper, olive brand, terracotta actions.
  static const recraft = AppPalette(
    brightness: Brightness.light,
    background: Color(0xFFF5F1E5),
    surface: Color(0xFFFFFCF4),
    primary: Color(0xFF626C49),
    onPrimary: Color(0xFFFFFFFF),
    accent: Color(0xFFA44F2C),
    onAccent: Color(0xFFFFFFFF),
    textStrong: Color(0xFF303222),
    textMuted: Color(0xFF626C49),
    outline: Color(0xFF626C49),
  );

  final Brightness brightness;
  final Color background;
  final Color surface;

  /// Brand colour: wordmark, outlined actions, secondary text.
  final Color primary;
  final Color onPrimary;

  /// Call-to-action colour (terracotta).
  final Color accent;
  final Color onAccent;
  final Color textStrong;
  final Color textMuted;
  final Color outline;

  @override
  AppPalette copyWith({
    Brightness? brightness,
    Color? background,
    Color? surface,
    Color? primary,
    Color? onPrimary,
    Color? accent,
    Color? onAccent,
    Color? textStrong,
    Color? textMuted,
    Color? outline,
  }) {
    return AppPalette(
      brightness: brightness ?? this.brightness,
      background: background ?? this.background,
      surface: surface ?? this.surface,
      primary: primary ?? this.primary,
      onPrimary: onPrimary ?? this.onPrimary,
      accent: accent ?? this.accent,
      onAccent: onAccent ?? this.onAccent,
      textStrong: textStrong ?? this.textStrong,
      textMuted: textMuted ?? this.textMuted,
      outline: outline ?? this.outline,
    );
  }

  @override
  AppPalette lerp(AppPalette? other, double t) {
    if (other == null) return this;
    return AppPalette(
      brightness: t < 0.5 ? brightness : other.brightness,
      background: Color.lerp(background, other.background, t)!,
      surface: Color.lerp(surface, other.surface, t)!,
      primary: Color.lerp(primary, other.primary, t)!,
      onPrimary: Color.lerp(onPrimary, other.onPrimary, t)!,
      accent: Color.lerp(accent, other.accent, t)!,
      onAccent: Color.lerp(onAccent, other.onAccent, t)!,
      textStrong: Color.lerp(textStrong, other.textStrong, t)!,
      textMuted: Color.lerp(textMuted, other.textMuted, t)!,
      outline: Color.lerp(outline, other.outline, t)!,
    );
  }
}
