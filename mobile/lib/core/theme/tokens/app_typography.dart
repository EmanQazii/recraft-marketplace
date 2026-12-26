import 'package:flutter/material.dart';

/// Font family bundled in pubspec.yaml (Plus Jakarta Sans, SIL Open Font License).
abstract final class AppFonts {
  static const body = 'PlusJakartaSans';
  static const display = body;
}

/// Text styles by role, without colour. Colour comes from the palette at the call site, so
/// the same type scale works with any palette.
///
/// Weights: 400 body, 500 supporting, 600 labels and chips, 700 titles and buttons, 800
/// prices only.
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
    required this.price,
  });

  /// The ReCraft redesign type scale.
  static const recraft = AppTypography(
    display: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 28,
      height: 34 / 28,
      letterSpacing: -0.56,
    ),
    title: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 26,
      height: 32 / 26,
      letterSpacing: -0.52,
    ),
    cardTitle: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 15,
      height: 20 / 15,
    ),
    brand: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w800,
      fontSize: 28,
      height: 34 / 28,
      letterSpacing: -0.56,
    ),
    body: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 15,
      height: 23 / 15,
    ),
    bodySmall: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w400,
      fontSize: 14,
      height: 21 / 14,
    ),
    label: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w600,
      fontSize: 14,
      height: 18 / 14,
    ),
    note: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w500,
      fontSize: 13,
      height: 18 / 13,
    ),
    caption: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w600,
      fontSize: 13,
      height: 18 / 13,
    ),
    micro: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w500,
      fontSize: 12,
      height: 16 / 12,
    ),
    headline: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 18,
      height: 24 / 18,
      letterSpacing: -0.18,
    ),
    barTitle: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 17,
      height: 22 / 17,
    ),
    tabTitle: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w700,
      fontSize: 24,
      height: 30 / 24,
      letterSpacing: -0.48,
    ),
    navLabel: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w600,
      fontSize: 11,
      height: 14 / 11,
    ),
    price: TextStyle(
      fontFamily: AppFonts.body,
      fontWeight: FontWeight.w800,
      fontSize: 17,
      height: 22 / 17,
      fontFeatures: [FontFeature.tabularFigures()],
    ),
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

  /// Buttons, field labels, links and chips.
  final TextStyle label;

  /// Helper and guidance lines.
  final TextStyle note;

  /// Small print (brand promise).
  final TextStyle caption;

  /// Smallest text: metadata, card descriptions, password rules.
  final TextStyle micro;

  /// Card and section headings (Studio cards, settings groups).
  final TextStyle headline;

  /// Centered title of an inner-screen header.
  final TextStyle barTitle;

  /// Big title in a tab header ("Studio").
  final TextStyle tabTitle;

  /// Bottom navigation labels.
  final TextStyle navLabel;

  /// Prices: the heaviest weight in the app, with tabular figures.
  final TextStyle price;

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
    TextStyle? price,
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
      price: price ?? this.price,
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
      price: mix(price, other.price),
    );
  }
}
