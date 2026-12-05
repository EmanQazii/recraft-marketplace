import 'package:flutter/material.dart';

/// Every colour the app uses, by role. Widgets read roles ("accent"), never hex values,
/// so a new theme is one new [AppPalette] instance.
@immutable
class AppPalette extends ThemeExtension<AppPalette> {
  const AppPalette({
    required this.brightness,
    required this.background,
    required this.surface,
    required this.field,
    required this.primary,
    required this.onPrimary,
    required this.accent,
    required this.onAccent,
    required this.textStrong,
    required this.textMuted,
    required this.textSubtle,
    required this.outline,
    required this.disabled,
    required this.onDisabled,
    required this.danger,
    required this.highlight,
    required this.warm,
    required this.line,
    required this.chrome,
    required this.selection,
    required this.sand,
  });

  /// ReCraft V1.0 (Figma variables): warm ivory paper, olive brand, terracotta actions.
  static const recraft = AppPalette(
    brightness: Brightness.light,
    background: Color(0xFFF5F1E5),
    surface: Color(0xFFFFFCF4),
    field: Color(0xFFFCF5E9), // cream/base
    primary: Color(0xFF626C49), // brand/primary
    onPrimary: Color(0xFFFFFFFF),
    accent: Color(0xFFA44F2C), // brand/secondary-terracotta
    onAccent: Color(0xFFFFFFFF),
    textStrong: Color(0xFF303222), // ink/base
    textMuted: Color(0xFF626C49),
    textSubtle: Color(0xFF6F6A58), // muted/base
    outline: Color(0xFF626C49),
    disabled: Color(0xFFE3CDBC), // "Continue · Disabled"
    onDisabled: Color(0xFF303222),
    danger: Color(0xFFB3261E),
    highlight: Color(0xFFEFE3CF), // blush/base
    warm: Color(0xFFB88531), // brand/secondary-ochre
    line: Color(0xFFE6D8C2), // line/base
    chrome: Color(0xFFF8F5EC), // bottom navigation
    selection: Color(0xFFE4E8D5), // active olive pill
    sand: Color(0xFFD1B493), // sand/base
  );

  final Brightness brightness;
  final Color background;
  final Color surface;

  /// Fill of inputs and selectable cards.
  final Color field;

  /// Brand colour: wordmark, outlined actions, labels.
  final Color primary;
  final Color onPrimary;

  /// Call-to-action colour (terracotta).
  final Color accent;
  final Color onAccent;
  final Color textStrong;
  final Color textMuted;

  /// Quieter neutral text: hints and helper lines.
  final Color textSubtle;
  final Color outline;

  /// Fill and text of a disabled primary action.
  final Color disabled;
  final Color onDisabled;

  /// Errors and destructive actions.
  final Color danger;

  /// Soft tint behind selected or emphasised content.
  final Color highlight;

  /// Secondary accent (ochre) for badges and small details.
  final Color warm;

  /// Hairlines and card borders.
  final Color line;

  /// Bars that frame the content (bottom navigation).
  final Color chrome;

  /// Pill behind the selected navigation destination.
  final Color selection;

  /// Warm sand for feature cards, icon discs and header buttons.
  final Color sand;

  @override
  AppPalette copyWith({
    Brightness? brightness,
    Color? background,
    Color? surface,
    Color? field,
    Color? primary,
    Color? onPrimary,
    Color? accent,
    Color? onAccent,
    Color? textStrong,
    Color? textMuted,
    Color? textSubtle,
    Color? outline,
    Color? disabled,
    Color? onDisabled,
    Color? danger,
    Color? highlight,
    Color? warm,
    Color? line,
    Color? chrome,
    Color? selection,
    Color? sand,
  }) {
    return AppPalette(
      brightness: brightness ?? this.brightness,
      background: background ?? this.background,
      surface: surface ?? this.surface,
      field: field ?? this.field,
      primary: primary ?? this.primary,
      onPrimary: onPrimary ?? this.onPrimary,
      accent: accent ?? this.accent,
      onAccent: onAccent ?? this.onAccent,
      textStrong: textStrong ?? this.textStrong,
      textMuted: textMuted ?? this.textMuted,
      textSubtle: textSubtle ?? this.textSubtle,
      outline: outline ?? this.outline,
      disabled: disabled ?? this.disabled,
      onDisabled: onDisabled ?? this.onDisabled,
      danger: danger ?? this.danger,
      highlight: highlight ?? this.highlight,
      warm: warm ?? this.warm,
      line: line ?? this.line,
      chrome: chrome ?? this.chrome,
      selection: selection ?? this.selection,
      sand: sand ?? this.sand,
    );
  }

  @override
  AppPalette lerp(AppPalette? other, double t) {
    if (other == null) return this;
    Color mix(Color a, Color b) => Color.lerp(a, b, t)!;
    return AppPalette(
      brightness: t < 0.5 ? brightness : other.brightness,
      background: mix(background, other.background),
      surface: mix(surface, other.surface),
      field: mix(field, other.field),
      primary: mix(primary, other.primary),
      onPrimary: mix(onPrimary, other.onPrimary),
      accent: mix(accent, other.accent),
      onAccent: mix(onAccent, other.onAccent),
      textStrong: mix(textStrong, other.textStrong),
      textMuted: mix(textMuted, other.textMuted),
      textSubtle: mix(textSubtle, other.textSubtle),
      outline: mix(outline, other.outline),
      disabled: mix(disabled, other.disabled),
      onDisabled: mix(onDisabled, other.onDisabled),
      danger: mix(danger, other.danger),
      highlight: mix(highlight, other.highlight),
      warm: mix(warm, other.warm),
      line: mix(line, other.line),
      chrome: mix(chrome, other.chrome),
      selection: mix(selection, other.selection),
      sand: mix(sand, other.sand),
    );
  }
}
