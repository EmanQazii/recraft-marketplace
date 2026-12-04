import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// Figma "ReCraft / Section header": a 22 px title with an optional action ("See all").
class SectionHeader extends StatelessWidget {
  const SectionHeader({super.key, required this.title, this.action, this.onAction, this.trailing});

  final String title;
  final String? action;
  final VoidCallback? onAction;

  /// Decoration on the right instead of an action (the botanical flourish).
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Expanded(
          child: Semantics(
            header: true,
            child: Text(
              title,
              style: context.type.headline.copyWith(color: palette.textStrong, fontSize: 22),
            ),
          ),
        ),
        if (action != null)
          TextButton(
            onPressed: onAction,
            style: TextButton.styleFrom(
              foregroundColor: palette.textSubtle,
              textStyle: context.type.label.copyWith(fontSize: 13),
            ),
            child: Text(action!),
          ),
        ?trailing,
      ],
    );
  }
}
