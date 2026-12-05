import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// How a [StatusBadge] is coloured.
enum StatusTone {
  /// Approved, active, done.
  positive,

  /// Waiting on someone (pending review).
  waiting,

  /// Needs the user's attention (rejected, suspended).
  attention,

  /// Not started, drafts, "Soon".
  neutral,
}

/// A small rounded status label, e.g. "Approved", "Under review", "Soon". With an [icon]
/// it follows the Figma "ReCraft / Status badge": icon, text and colour, never colour alone.
class StatusBadge extends StatelessWidget {
  const StatusBadge({super.key, required this.label, this.tone = StatusTone.neutral, this.icon});

  final String label;
  final StatusTone tone;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final (background, foreground) = switch (tone) {
      StatusTone.positive => (palette.selection, palette.primary),
      StatusTone.waiting => (palette.warm.withValues(alpha: 0.16), const Color(0xFF7A5718)),
      StatusTone.attention => (palette.danger.withValues(alpha: 0.10), palette.danger),
      StatusTone.neutral => (palette.highlight, palette.textSubtle),
    };
    final text = Text(
      label,
      style: context.type.micro.copyWith(color: foreground, fontWeight: FontWeight.w500),
    );
    return Container(
      padding: EdgeInsets.fromLTRB(icon == null ? AppSpacing.xs : 6, 3, AppSpacing.xs, 3),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(AppRadii.pill),
      ),
      child: icon == null
          ? text
          : Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(icon, size: 14, color: foreground),
                const SizedBox(width: 4),
                Flexible(child: text),
              ],
            ),
    );
  }
}
