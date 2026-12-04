import 'package:flutter/material.dart';

import 'tokens/app_dimens.dart';
import 'tokens/app_palette.dart';
import 'tokens/app_typography.dart';

/// Builds Material [ThemeData] from the design tokens. Material widgets (buttons, inputs,
/// sheets) pick up the brand from here; custom widgets read the token extensions directly.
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
          error: palette.danger,
        );

    const pillShape = StadiumBorder();
    const buttonSize = Size.fromHeight(AppSizes.buttonHeight);

    OutlineInputBorder border(Color color, [double width = AppSizes.borderWidth]) =>
        OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.field),
          borderSide: BorderSide(color: color, width: width),
        );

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
          disabledBackgroundColor: palette.disabled,
          disabledForegroundColor: palette.onDisabled,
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
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: palette.field,
        hintStyle: typography.body.copyWith(color: palette.textMuted.withValues(alpha: 0.85)),
        errorStyle: typography.micro.copyWith(color: palette.danger),
        errorMaxLines: 2,
        contentPadding: const EdgeInsets.symmetric(horizontal: 15, vertical: 15),
        border: border(palette.outline),
        enabledBorder: border(palette.outline),
        focusedBorder: border(palette.primary, AppSizes.focusWidth),
        errorBorder: border(palette.danger),
        focusedErrorBorder: border(palette.danger, AppSizes.focusWidth),
        disabledBorder: border(palette.outline.withValues(alpha: 0.4)),
      ),
      textSelectionTheme: TextSelectionThemeData(
        cursorColor: palette.primary,
        selectionColor: palette.primary.withValues(alpha: 0.25),
        selectionHandleColor: palette.primary,
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: palette.field,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        dragHandleColor: palette.outline.withValues(alpha: 0.4),
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(AppRadii.lg)),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        elevation: 2,
        backgroundColor: palette.textStrong,
        contentTextStyle: typography.bodySmall.copyWith(color: palette.field),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.field)),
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
