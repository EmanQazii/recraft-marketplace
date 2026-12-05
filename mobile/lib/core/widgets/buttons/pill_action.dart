import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// Figma quick action: an outlined cream pill with an icon ("+ Add Material").
class PillAction extends StatelessWidget {
  const PillAction({super.key, required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;

  /// Null disables it.
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return OutlinedButton.icon(
      onPressed: onTap,
      icon: Icon(icon, size: 20),
      label: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis),
      style: OutlinedButton.styleFrom(
        foregroundColor: palette.primary,
        backgroundColor: palette.field,
        minimumSize: const Size.fromHeight(40),
        padding: const EdgeInsets.symmetric(horizontal: 10),
        side: BorderSide(color: palette.line),
        shape: const StadiumBorder(),
        textStyle: context.type.label.copyWith(fontSize: 15, fontWeight: FontWeight.w600),
      ),
    );
  }
}
