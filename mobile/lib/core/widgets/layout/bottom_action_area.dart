import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';

/// Figma "Fixed action area": a hairline, an optional summary row ("0 lots selected" and a
/// total), and the screen's main action. Goes in `Scaffold.bottomNavigationBar` so snack bars
/// float above it.
class BottomActionArea extends StatelessWidget {
  const BottomActionArea({super.key, required this.child, this.leading, this.trailing, this.above});

  /// Usually an `AppButton`.
  final Widget child;

  /// The summary row: a count on the left, an amount on the right.
  final String? leading;
  final String? trailing;

  /// Anything else above the button, e.g. a form error.
  final Widget? above;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final hasSummary = leading != null || trailing != null;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: palette.surface,
        boxShadow: const [
          BoxShadow(color: Color(0x14302F26), blurRadius: 16, offset: Offset(0, -4)),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 12, AppSpacing.pageGutter, 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (hasSummary)
                Padding(
                  padding: const EdgeInsets.only(bottom: AppSpacing.xs),
                  child: Row(
                    children: [
                      Expanded(
                        child: AnimatedSwitcher(
                          duration: AppMotion.fast,
                          layoutBuilder: (current, previous) => Stack(
                            alignment: Alignment.centerLeft,
                            children: [...previous, ?current],
                          ),
                          child: Text(
                            leading ?? '',
                            key: ValueKey(leading),
                            style: type.label.copyWith(color: palette.textStrong),
                          ),
                        ),
                      ),
                      if (trailing != null)
                        AnimatedSwitcher(
                          duration: AppMotion.fast,
                          child: Text(
                            trailing!,
                            key: ValueKey(trailing),
                            style: type.price.copyWith(color: palette.accent),
                          ),
                        ),
                    ],
                  ),
                ),
              ?above,
              child,
            ],
          ),
        ),
      ),
    );
  }
}
