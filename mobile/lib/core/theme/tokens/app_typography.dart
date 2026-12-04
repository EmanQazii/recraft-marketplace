import 'package:flutter/material.dart';

/// Font families bundled in pubspec.yaml.
abstract final class AppFonts {
  static const body = 'Roboto';
  static const display = 'RobotoCondensed';
}

/// Text styles by role, without colour. Colour comes from the palette at the call site, so
/// the same type scale works with any palette.
@immutable
class AppTypography extends ThemeExtension<AppTypography> {
  const AppTypography({
    required this.display,
    required this.title,
    required this.cardTitle,
    required this.brand,
    required this.body,
    required this.bodySmall,
    required this.label,
    required this.note,
    required this.caption,
    required this.micro,
    required this.headline,
    required this.barTitle,
    required this.tabTitle,
    required this.navLabel,
  });

  /// Sizes from ReCraft V1.0 (Figma variables size/12 to size/28, display 40/44).
  static const recraft = AppTypography(
    display: TextStyle(
      fontFamily: AppFonts.display,
      fontWeight: FontWeight.w700,
      fontSize: 40,
      height: 44 / 40,
      letterSpacing: -0.4,
    ),
    title: TextStyle(
      fontFamily: AppFonts.display,
      fontWeight: FontWeight.w700,
      fontSize: 32,
      height: 36 / 32,
      letterSpacing: -0.4,
    ),
    cardTitle: TextStyle(
      fontFamily: AppFonts.display,
      fontWeight: FontWeight.w700,
      fontSize: 15,
      height: 20 / 15,
    ),
    brand: TextStyle(fontFamily: AppFonts.body, fontWeight: FontWeight.w700, fontSize: 28),
    body: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 15,
      height: 22 / 15,
    ),
    bodySmall: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 14,
      height: 20 / 14,
    ),
    label: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w500,
      fontSize: 14,
      height: 18 / 14,
    ),
    note: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 13,
      height: 18 / 13,
    ),
    caption: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 13,
      height: 18 / 13,
      letterSpacing: 0.6,
    ),
    micro: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 12,
      height: 16 / 12,
    ),
    headline: TextStyle(
      fontFamily: AppFonts.display,
      fontWeight: FontWeight.w700,
      fontSize: 23,
      height: 1.23,
    ),
    barTitle: TextStyle(fontFamily: AppFonts.display, fontWeight: FontWeight.w700, fontSize: 19),
    tabTitle: TextStyle(fontFamily: AppFonts.display, fontWeight: FontWeight.w700, fontSize: 29),
    navLabel: TextStyle(fontFamily: AppFonts.body, fontWeight: FontWeight.w400, fontSize: 11),
  );

  /// Hero headlines (welcome, log in).
  final TextStyle display;

  /// Screen titles (sign up, onboarding).
  final TextStyle title;

  /// Titles inside cards and choices.
  final TextStyle cardTitle;

  /// The ReCraft wordmark.
  final TextStyle brand;
  final TextStyle body;
  final TextStyle bodySmall;

  /// Buttons, field labels, links.
  final TextStyle label;

  /// Helper and guidance lines.
  final TextStyle note;

  /// Spaced-out small print (brand promise).
  final TextStyle caption;

  /// Smallest text: card descriptions, password rules.
  final TextStyle micro;

  /// Card and section headings (Studio cards, settings groups).
  final TextStyle headline;

  /// Centered title of an inner-screen header.
  final TextStyle barTitle;

  /// Big title in a tab header ("Studio").
  final TextStyle tabTitle;

  /// Bottom navigation labels.
  final TextStyle navLabel;

  @override
  AppTypography copyWith({
    TextStyle? display,
    TextStyle? title,
    TextStyle? cardTitle,
    TextStyle? brand,
    TextStyle? body,
    TextStyle? bodySmall,
    TextStyle? label,
    TextStyle? note,
    TextStyle? caption,
    TextStyle? micro,
    TextStyle? headline,
    TextStyle? barTitle,
    TextStyle? tabTitle,
    TextStyle? navLabel,
  }) {
    return AppTypography(
      display: display ?? this.display,
      title: title ?? this.title,
      cardTitle: cardTitle ?? this.cardTitle,
      brand: brand ?? this.brand,
      body: body ?? this.body,
      bodySmall: bodySmall ?? this.bodySmall,
      label: label ?? this.label,
      note: note ?? this.note,
      caption: caption ?? this.caption,
      micro: micro ?? this.micro,
      headline: headline ?? this.headline,
      barTitle: barTitle ?? this.barTitle,
      tabTitle: tabTitle ?? this.tabTitle,
      navLabel: navLabel ?? this.navLabel,
    );
  }

  @override
  AppTypography lerp(AppTypography? other, double t) {
    if (other == null) return this;
    TextStyle mix(TextStyle a, TextStyle b) => TextStyle.lerp(a, b, t)!;
    return AppTypography(
      display: mix(display, other.display),
      title: mix(title, other.title),
      cardTitle: mix(cardTitle, other.cardTitle),
      brand: mix(brand, other.brand),
      body: mix(body, other.body),
      bodySmall: mix(bodySmall, other.bodySmall),
      label: mix(label, other.label),
      note: mix(note, other.note),
      caption: mix(caption, other.caption),
      micro: mix(micro, other.micro),
      headline: mix(headline, other.headline),
      barTitle: mix(barTitle, other.barTitle),
      tabTitle: mix(tabTitle, other.tabTitle),
      navLabel: mix(navLabel, other.navLabel),
    );
  }
}
