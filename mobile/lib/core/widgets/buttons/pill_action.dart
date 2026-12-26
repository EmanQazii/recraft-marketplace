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
        foregroundColor: palette.primaryDeep,
        backgroundColor: palette.tonal,
        minimumSize: const Size.fromHeight(42),
        padding: const EdgeInsets.symmetric(horizontal: 12),
        side: BorderSide.none,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: context.type.label.copyWith(fontSize: 14, fontWeight: FontWeight.w700),
      ),
    );
  }
}
