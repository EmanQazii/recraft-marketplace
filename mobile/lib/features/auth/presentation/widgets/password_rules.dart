import 'package:flutter/material.dart';

import '../../../../core/forms/validators.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';

/// Live password checklist under the sign-up password field. Replaces the static Figma
/// hint "Use 8+ characters, a number and a symbol." with the same three rules, each ticking
/// green as it is met. [highlightMissing] turns unmet rules red after a failed submit.
class PasswordRules extends StatelessWidget {
  const PasswordRules({super.key, required this.password, this.highlightMissing = false});

  final String password;
  final bool highlightMissing;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: AppSpacing.xs,
      runSpacing: AppSpacing.xs,
      children: [
        for (final rule in PasswordRule.values)
          _RuleChip(
            label: rule.label,
            met: rule.isMet(password),
            missing: highlightMissing && !rule.isMet(password),
          ),
      ],
    );
  }
}

class _RuleChip extends StatelessWidget {
  const _RuleChip({required this.label, required this.met, required this.missing});

  final String label;
  final bool met;
  final bool missing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final color = met ? palette.primary : (missing ? palette.danger : palette.textSubtle);
    return Semantics(
      label: '$label, ${met ? 'done' : 'not yet'}',
      excludeSemantics: true,
      child: AnimatedContainer(
        duration: AppMotion.medium,
        curve: AppMotion.emphasized,
        padding: const EdgeInsets.fromLTRB(6, 3, 10, 3),
        decoration: BoxDecoration(
          color: met ? palette.highlight : Colors.transparent,
          borderRadius: BorderRadius.circular(AppRadii.pill),
          border: Border.all(color: color.withValues(alpha: met ? 0 : 0.5)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            AnimatedSwitcher(
              duration: AppMotion.medium,
              transitionBuilder: (child, animation) => ScaleTransition(
                scale: CurvedAnimation(parent: animation, curve: AppMotion.spring),
                child: child,
              ),
              child: Icon(
                met ? Icons.check_circle_rounded : Icons.circle_outlined,
                key: ValueKey(met),
                size: 14,
                color: color,
              ),
            ),
            const SizedBox(width: AppSpacing.xxs),
            AnimatedDefaultTextStyle(
              duration: AppMotion.medium,
              style: context.type.micro.copyWith(color: color),
              child: Text(label),
            ),
          ],
        ),
      ),
    );
  }
}
