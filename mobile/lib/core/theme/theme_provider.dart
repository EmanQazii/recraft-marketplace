import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app_theme.dart';
import 'tokens/app_palette.dart';

/// The active palette. Swapping themes later (dark mode, seasonal) means setting a different
/// [AppPalette] here; every screen rebuilds with it.
final paletteProvider = Provider<AppPalette>((ref) => AppPalette.recraft);

final themeProvider = Provider<ThemeData>(
  (ref) => AppTheme.build(palette: ref.watch(paletteProvider)),
);
