import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// Figma toggle row ("Delivery available"): a title, a note under it and a switch, on an
/// outlined ivory field.
class SwitchRow extends StatelessWidget {
  const SwitchRow({
    super.key,
    required this.title,
    required this.value,
    required this.onChanged,
    this.subtitle,
  });

  final String title;
  final String? subtitle;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Material(
      color: palette.background,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(11),
        side: BorderSide(color: palette.line),
      ),
      child: SwitchListTile.adaptive(
        value: value,
        onChanged: onChanged,
        activeTrackColor: palette.primary,
        contentPadding: const EdgeInsets.symmetric(horizontal: 10),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
        title: Text(title, style: type.label.copyWith(color: palette.textStrong)),
        subtitle: subtitle == null
            ? null
            : Text(subtitle!, style: type.micro.copyWith(color: palette.textSubtle)),
      ),
    );
  }
}
