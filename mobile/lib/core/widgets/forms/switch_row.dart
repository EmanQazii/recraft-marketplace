import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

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
      color: palette.tonal.withValues(alpha: 0.6),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.field)),
      child: SwitchListTile.adaptive(
        value: value,
        onChanged: onChanged,
        activeTrackColor: palette.primary,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.field)),
        title: Text(title, style: type.label.copyWith(color: palette.textStrong)),
        subtitle: subtitle == null
            ? null
            : Text(subtitle!, style: type.micro.copyWith(color: palette.textSubtle)),
      ),
    );
  }
}
