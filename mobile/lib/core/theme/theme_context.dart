import 'package:flutter/material.dart';

import 'tokens/app_palette.dart';
import 'tokens/app_typography.dart';

/// Short access to the design tokens: `context.palette.accent`, `context.type.body`.
extension ThemeTokens on BuildContext {
  AppPalette get palette => Theme.of(this).extension<AppPalette>()!;
  AppTypography get type => Theme.of(this).extension<AppTypography>()!;
}
