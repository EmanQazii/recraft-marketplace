import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// A message above a form's main action, e.g. "Incorrect email or password." It slides open
/// when [message] is set and closes when it is null. Screen readers announce it.
class FormBanner extends StatelessWidget {
  const FormBanner({super.key, required this.message});

  final String? message;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final text = message;
    return Reveal(
      visible: text != null,
      child: Padding(
        key: ValueKey(text),
        padding: const EdgeInsets.only(bottom: AppSpacing.sm),
        child: Semantics(
          liveRegion: true,
          child: Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm, vertical: 10),
            decoration: BoxDecoration(
              color: palette.danger.withValues(alpha: 0.08),
              borderRadius: BorderRadius.circular(AppRadii.field),
              border: Border.all(color: palette.danger.withValues(alpha: 0.35)),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.error_outline_rounded, size: 20, color: palette.danger),
                const SizedBox(width: AppSpacing.xs),
                Expanded(
                  child: Text(
                    text ?? '',
                    style: context.type.note.copyWith(color: palette.textStrong),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
