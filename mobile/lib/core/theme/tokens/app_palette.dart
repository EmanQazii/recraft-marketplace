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
    required this.well,
    required this.primary,
    required this.onPrimary,
    required this.primaryDeep,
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
    required this.tonal,
    required this.warm,
    required this.line,
    required this.chrome,
    required this.selection,
    required this.onSelection,
    required this.sand,
    required this.accentTint,
    required this.onAccentTint,
    required this.timber,
    required this.timberTint,
    required this.onTimberTint,
    required this.mustardTint,
    required this.onMustardTint,
    required this.success,
    required this.successTint,
    required this.onSuccessTint,
    required this.oak,
    required this.burnt,
    required this.sheet,
  });

  /// ReCraft redesign: cream ground, borderless tonal surfaces, olive brand, terracotta
  /// transactions, timber for materials, mustard as a small accent.
  static const recraft = AppPalette(
    brightness: Brightness.light,
    background: Color(0xFFF5F1E6),
    surface: Color(0xFFFCF9F0),
    field: Color(0xFFFCF9F0),
    well: Color(0xFFFFFDF7),
    primary: Color(0xFF626C49),
    onPrimary: Color(0xFFFFFFFF),
    primaryDeep: Color(0xFF454D35),
    accent: Color(0xFFA65030),
    onAccent: Color(0xFFFFFFFF),
    textStrong: Color(0xFF302F26),
    textMuted: Color(0xFF55534A),
    textSubtle: Color(0xFF67645A),
    outline: Color(0xFF626C49),
    disabled: Color(0xFFE7DFCF),
    onDisabled: Color(0xFF77736A),
    danger: Color(0xFFB3261E),
    highlight: Color(0xFFEFE7D6),
    tonal: Color(0xFFEFE7D6),
    warm: Color(0xFFE2A93B),
    line: Color(0xFFE8E1D2),
    chrome: Color(0xFFFCF9F0),
    selection: Color(0xFFE4E8D5),
    onSelection: Color(0xFF3C4430),
    sand: Color(0xFFD1B493),
    accentTint: Color(0xFFF3E1D6),
    onAccentTint: Color(0xFF8F4126),
    timber: Color(0xFF8A5A2B),
    timberTint: Color(0xFFF0E3CF),
    onTimberTint: Color(0xFF6B4420),
    mustardTint: Color(0xFFF6E9CC),
    onMustardTint: Color(0xFF6A4A16),
    success: Color(0xFF3F7A4F),
    successTint: Color(0xFFE1EEDF),
    onSuccessTint: Color(0xFF2F6440),
    oak: Color(0xFFD9BA8C),
    burnt: Color(0xFF5A3A1E),
    sheet: Color(0xFFF7F2E7),
  );

  final Brightness brightness;

  /// Warm cream ground of every screen.
  final Color background;

  /// Raised surface: cards, sheets, the bottom bar.
  final Color surface;

  /// Fill of cards, selectable cards and quiet surfaces (cream).
  final Color field;

  /// Light well of text fields and the search bar: no outline at rest.
  final Color well;

  /// Brand colour (olive): brand actions, selected states, links.
  final Color primary;
  final Color onPrimary;

  /// Dark olive: selected chips and tabs, craftsman surfaces.
  final Color primaryDeep;

  /// Terracotta: prices and the transactional action of a screen.
  final Color accent;
  final Color onAccent;

  /// Charcoal: titles and body text.
  final Color textStrong;

  /// Secondary text: descriptions, supporting lines.
  final Color textMuted;

  /// Quieter text: hints, metadata, helper lines.
  final Color textSubtle;

  /// Focus ring and the rare outline that is really needed.
  final Color outline;

  /// Fill of a disabled action.
  final Color disabled;

  /// Text of a disabled action.
  final Color onDisabled;

  /// Errors and destructive actions.
  final Color danger;

  /// Tonal fill: unselected chips, tracks, icon discs.
  final Color highlight;

  /// Secondary buttons: a tonal fill, never an outline.
  final Color tonal;

  /// Mustard: star ratings, grades and anything waiting. Not for text.
  final Color warm;

  /// Hairlines between rows (charcoal at about 8%).
  final Color line;

  /// Bars that frame the content (bottom navigation).
  final Color chrome;

  /// Olive tint: the selected navigation pill, craftsman tags.
  final Color selection;

  /// Text on the olive tint.
  final Color onSelection;

  /// Warm sand for feature cards, icon discs and header buttons.
  final Color sand;

  /// Terracotta tint: product chips and bands.
  final Color accentTint;

  /// Text on the terracotta tint.
  final Color onAccentTint;

  /// Timber brown: the materials marketplace signature.
  final Color timber;

  /// Timber tint: material chips and the just-listed band.
  final Color timberTint;

  /// Text on the timber tint.
  final Color onTimberTint;

  /// Mustard tint: waiting banners and badges.
  final Color mustardTint;

  /// Text on the mustard tint, and mustard-coloured text.
  final Color onMustardTint;

  /// Success and availability dots.
  final Color success;

  /// Success tint behind positive badges.
  final Color successTint;

  /// Text on the success tint.
  final Color onSuccessTint;

  /// Light oak: the base of the wood surfaces.
  final Color oak;

  /// Burnt brown: text that sits straight on wood.
  final Color burnt;

  /// The cream sheet laid over wood screens.
  final Color sheet;

  @override
  AppPalette copyWith({
    Brightness? brightness,
    Color? background,
    Color? surface,
    Color? field,
    Color? well,
    Color? primary,
    Color? onPrimary,
    Color? primaryDeep,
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
    Color? tonal,
    Color? warm,
    Color? line,
    Color? chrome,
    Color? selection,
    Color? onSelection,
    Color? sand,
    Color? accentTint,
    Color? onAccentTint,
    Color? timber,
    Color? timberTint,
    Color? onTimberTint,
    Color? mustardTint,
    Color? onMustardTint,
    Color? success,
    Color? successTint,
    Color? onSuccessTint,
    Color? oak,
    Color? burnt,
    Color? sheet,
  }) {
    return AppPalette(
      brightness: brightness ?? this.brightness,
      background: background ?? this.background,
      surface: surface ?? this.surface,
      field: field ?? this.field,
      well: well ?? this.well,
      primary: primary ?? this.primary,
      onPrimary: onPrimary ?? this.onPrimary,
      primaryDeep: primaryDeep ?? this.primaryDeep,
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
      tonal: tonal ?? this.tonal,
      warm: warm ?? this.warm,
      line: line ?? this.line,
      chrome: chrome ?? this.chrome,
      selection: selection ?? this.selection,
      onSelection: onSelection ?? this.onSelection,
      sand: sand ?? this.sand,
      accentTint: accentTint ?? this.accentTint,
      onAccentTint: onAccentTint ?? this.onAccentTint,
      timber: timber ?? this.timber,
      timberTint: timberTint ?? this.timberTint,
      onTimberTint: onTimberTint ?? this.onTimberTint,
      mustardTint: mustardTint ?? this.mustardTint,
      onMustardTint: onMustardTint ?? this.onMustardTint,
      success: success ?? this.success,
      successTint: successTint ?? this.successTint,
      onSuccessTint: onSuccessTint ?? this.onSuccessTint,
      oak: oak ?? this.oak,
      burnt: burnt ?? this.burnt,
      sheet: sheet ?? this.sheet,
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
      well: mix(well, other.well),
      primary: mix(primary, other.primary),
      onPrimary: mix(onPrimary, other.onPrimary),
      primaryDeep: mix(primaryDeep, other.primaryDeep),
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
      tonal: mix(tonal, other.tonal),
      warm: mix(warm, other.warm),
      line: mix(line, other.line),
      chrome: mix(chrome, other.chrome),
      selection: mix(selection, other.selection),
      onSelection: mix(onSelection, other.onSelection),
      sand: mix(sand, other.sand),
      accentTint: mix(accentTint, other.accentTint),
      onAccentTint: mix(onAccentTint, other.onAccentTint),
      timber: mix(timber, other.timber),
      timberTint: mix(timberTint, other.timberTint),
      onTimberTint: mix(onTimberTint, other.onTimberTint),
      mustardTint: mix(mustardTint, other.mustardTint),
      onMustardTint: mix(onMustardTint, other.onMustardTint),
      success: mix(success, other.success),
      successTint: mix(successTint, other.successTint),
      onSuccessTint: mix(onSuccessTint, other.onSuccessTint),
      oak: mix(oak, other.oak),
      burnt: mix(burnt, other.burnt),
      sheet: mix(sheet, other.sheet),
    );
  }
}
