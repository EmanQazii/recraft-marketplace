import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../../../core/widgets/selection/choice_card.dart';
import '../../../../core/widgets/selection/selection_mark.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';
import '../../domain/provider_profile.dart';
import '../widgets/step_intro.dart';

/// Figma "Provider application · 1 Choose role": Seller, Craftsman or Both as radio cards.
/// A role already approved or under review cannot be chosen and says why; "Both" shows only
/// while both roles are open.
class RoleStep extends StatelessWidget {
  const RoleStep({super.key, required this.form});

  final ApplicationForm form;

  @override
  Widget build(BuildContext context) {
    final seed = form.seed;
    final palette = context.palette;
    final roles = [
      ApplicationRole.seller,
      ApplicationRole.craftsman,
      if (seed.applicable.length == 2) ApplicationRole.both,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const StepIntro(title: ApplyStrings.roleTitle, body: ApplyStrings.roleBody),
        const SizedBox(height: 18),
        for (final (i, role) in roles.indexed) ...[
          if (i > 0) const SizedBox(height: 12),
          Entrance(
            delay: AppMotion.staggered(i + 1),
            child: _RoleOption(form: form, role: role),
          ),
        ],
        if (seed.applicable.isEmpty) ...[
          const SizedBox(height: 18),
          Text(
            ApplyStrings.nothingToApply,
            style: context.type.note.copyWith(color: palette.textStrong),
          ),
        ],
      ],
    );
  }
}

class _RoleOption extends StatelessWidget {
  const _RoleOption({required this.form, required this.role});

  final ApplicationForm form;
  final ApplicationRole role;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final seed = form.seed;
    final blocked = role.kinds.where((k) => !seed.canApply(k)).firstOrNull;
    final (title, body, art) = switch (role) {
      ApplicationRole.seller => (
        ApplyStrings.seller,
        ApplyStrings.sellerBody,
        AppAssets.roleSeller,
      ),
      ApplicationRole.craftsman => (
        ApplyStrings.craftsman,
        ApplyStrings.craftsmanBody,
        AppAssets.roleCraftsman,
      ),
      ApplicationRole.both => (ApplyStrings.both, ApplyStrings.bothBody, AppAssets.roleBoth),
    };
    final card = ChoiceCard(
      title: title,
      description: body,
      art: AppIcon(art, size: 56, color: palette.textStrong),
      shape: SelectionShape.circle,
      selected: blocked == null && form.role == role,
      onTap: () => form.chooseRole(role),
    );
    if (blocked == null) return card;
    final status = seed.capabilities.of(blocked).status;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        IgnorePointer(child: Opacity(opacity: 0.5, child: card)),
        const SizedBox(height: 4),
        Text(
          ApplyStrings.unavailable(blocked, status),
          style: context.type.micro.copyWith(color: palette.textSubtle),
        ),
      ],
    );
  }
}
