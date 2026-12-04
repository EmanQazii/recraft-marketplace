import 'package:flutter/material.dart';

import 'tokens/app_dimens.dart';
import 'tokens/app_palette.dart';
import 'tokens/app_typography.dart';

/// Builds Material [ThemeData] from the design tokens. Material widgets (buttons, inputs,
/// dialogs) pick up the brand from here; custom widgets read the token extensions directly.
abstract final class AppTheme {
  static ThemeData build({
    AppPalette palette = AppPalette.recraft,
    AppTypography typography = AppTypography.recraft,
  }) {
    final scheme = ColorScheme.fromSeed(seedColor: palette.primary, brightness: palette.brightness)
        .copyWith(
          primary: palette.primary,
          onPrimary: palette.onPrimary,
          secondary: palette.accent,
          onSecondary: palette.onAccent,
          surface: palette.background,
          onSurface: palette.textStrong,
          outline: palette.outline,
        );

    const pillShape = StadiumBorder();
    const buttonSize = Size.fromHeight(AppSizes.buttonHeight);

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      fontFamily: AppFonts.body,
      scaffoldBackgroundColor: palette.background,
      extensions: [palette, typography],
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: palette.accent,
          foregroundColor: palette.onAccent,
          minimumSize: buttonSize,
          shape: pillShape,
          textStyle: typography.label,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: palette.primary,
          minimumSize: buttonSize,
          shape: pillShape,
          side: BorderSide(color: palette.outline, width: AppSizes.outlineWidth),
          textStyle: typography.label,
        ),
      ),
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: FadeForwardsPageTransitionsBuilder(),
          TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
        },
      ),
    );
  }
}
