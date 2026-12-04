import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// A round portrait with the person's initials. The backend stores no profile photos yet,
/// so this stands in for the Figma "Account portrait".
class InitialsAvatar extends StatelessWidget {
  const InitialsAvatar({super.key, required this.name, this.size = 46});

  final String name;
  final double size;

  String get _initials {
    final parts = name.trim().split(RegExp(r'\s+')).where((p) => p.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    final first = parts.first[0];
    final last = parts.length > 1 ? parts.last[0] : '';
    return (first + last).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Semantics(
      excludeSemantics: true,
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [palette.primary, Color.lerp(palette.primary, palette.textStrong, 0.45)!],
          ),
        ),
        child: Text(
          _initials,
          style: context.type.headline.copyWith(
            color: palette.field,
            fontSize: size * 0.4,
            height: 1,
          ),
        ),
      ),
    );
  }
}
