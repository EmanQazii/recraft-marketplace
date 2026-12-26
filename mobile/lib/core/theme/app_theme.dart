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

    final buttonShape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(AppRadii.button),
    );
    const buttonSize = Size.fromHeight(AppSizes.buttonHeight);
    final buttonText = typography.label.copyWith(fontSize: 15, fontWeight: FontWeight.w700);

    // Fields are light wells with no outline at rest; focus draws a ring, errors a red one.
    OutlineInputBorder border(Color color, [double width = AppSizes.borderWidth]) =>
        OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.field),
          borderSide: BorderSide(color: color, width: width),
        );
    final quiet = OutlineInputBorder(
      borderRadius: BorderRadius.circular(AppRadii.field),
      borderSide: BorderSide(color: palette.line.withValues(alpha: 0.7)),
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
          shape: buttonShape,
          elevation: 0,
          textStyle: buttonText,
        ),
      ),
      // The secondary action: a tonal fill, no outline.
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: palette.textStrong,
          backgroundColor: palette.tonal,
          disabledForegroundColor: palette.onDisabled,
          minimumSize: buttonSize,
          shape: buttonShape,
          side: BorderSide.none,
          textStyle: buttonText,
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: palette.primary,
          textStyle: typography.label.copyWith(fontWeight: FontWeight.w700),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.sm)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: palette.well,
        hintStyle: typography.body.copyWith(color: palette.textSubtle),
        errorStyle: typography.micro.copyWith(color: palette.danger),
        errorMaxLines: 2,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
        border: quiet,
        enabledBorder: quiet,
        focusedBorder: border(palette.primary, AppSizes.focusWidth),
        errorBorder: border(palette.danger, 1.5),
        focusedErrorBorder: border(palette.danger, AppSizes.focusWidth),
        disabledBorder: border(Colors.transparent),
      ),
      dividerTheme: DividerThemeData(color: palette.line, thickness: 1, space: 1),
      dialogTheme: DialogThemeData(
        backgroundColor: palette.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.lg)),
        titleTextStyle: typography.headline.copyWith(color: palette.textStrong),
        contentTextStyle: typography.bodySmall.copyWith(color: palette.textMuted),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(
        color: palette.primary,
        linearTrackColor: palette.highlight,
        circularTrackColor: Colors.transparent,
      ),
      textSelectionTheme: TextSelectionThemeData(
        cursorColor: palette.primary,
        selectionColor: palette.primary.withValues(alpha: 0.25),
        selectionHandleColor: palette.primary,
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: palette.surface,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        dragHandleColor: palette.textSubtle.withValues(alpha: 0.35),
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(AppRadii.sheet)),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        elevation: 2,
        backgroundColor: palette.textStrong,
        contentTextStyle: typography.bodySmall.copyWith(color: palette.surface),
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
