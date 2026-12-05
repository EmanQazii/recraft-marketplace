import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/avatar/initials_avatar.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../plan_strings.dart';

/// Portrait, name, skill, and "★ 4.8 · Multan": the identity block of a craftsman on the
/// discovery and quote screens.
class CraftsmanIdentity extends StatelessWidget {
  const CraftsmanIdentity({
    super.key,
    required this.name,
    this.skill,
    this.rating,
    this.place,
    this.photoUrl,
  });

  final String name;
  final String? skill;
  final double? rating;
  final String? place;
  final String? photoUrl;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final details = [
      if (rating != null) Formats.rating(rating!),
      if (place != null && place!.isNotEmpty) place!,
    ].join('  ·  ');
    return Row(
      children: [
        SizedBox.square(
          dimension: 48,
          child: photoUrl == null
              ? InitialsAvatar(name: name, size: 48)
              : NetImage(url: photoUrl, radius: 24),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.label.copyWith(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: palette.textStrong,
                ),
              ),
              if (skill != null)
                Text(
                  skill!,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.label.copyWith(fontSize: 13, color: palette.primary),
                ),
              if (details.isNotEmpty)
                Row(
                  children: [
                    if (rating != null) ...[
                      Icon(Icons.star_rounded, size: 14, color: palette.warm),
                      const SizedBox(width: 2),
                    ],
                    Flexible(
                      child: Text(
                        details,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                      ),
                    ),
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }
}

/// Figma craftsman card on "Find Craftsmen": identity, their rate for the project when set,
/// "View Profile", and Select (which turns olive with a tick once chosen).
class CraftsmanPickCard extends StatelessWidget {
  const CraftsmanPickCard({
    super.key,
    required this.identity,
    required this.selected,
    required this.onSelect,
    required this.onProfile,
    this.labourFee,
    this.available = true,
  });

  final CraftsmanIdentity identity;
  final bool selected;
  final VoidCallback onSelect;
  final VoidCallback onProfile;
  final int? labourFee;

  /// Busy craftsmen cannot be invited.
  final bool available;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return AnimatedContainer(
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: selected ? palette.primary : Colors.transparent, width: 1.5),
      ),
      child: SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.fromLTRB(13, 13, 13, 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            identity,
            if (labourFee != null) ...[
              const SizedBox(height: 6),
              Text(
                PlanStrings.rate(labourFee!),
                style: type.micro.copyWith(fontSize: 12, color: palette.textStrong),
              ),
            ],
            SizedBox(
              width: double.infinity,
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                runSpacing: 4,
                children: [
                  TextButton(
                    onPressed: onProfile,
                    style: TextButton.styleFrom(
                      foregroundColor: palette.primary,
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                      textStyle: type.label.copyWith(fontSize: 14, fontWeight: FontWeight.w700),
                    ),
                    child: const Text(PlanStrings.viewProfile),
                  ),
                  if (!available)
                    Text(PlanStrings.busy, style: type.micro.copyWith(color: palette.textSubtle))
                  else
                    AnimatedSwitcher(
                      duration: AppMotion.fast,
                      transitionBuilder: (child, animation) =>
                          ScaleTransition(scale: animation, child: child),
                      child: FilledButton.icon(
                        key: ValueKey(selected),
                        onPressed: onSelect,
                        icon: selected
                            ? const Icon(Icons.check_rounded, size: 16)
                            : const SizedBox.shrink(),
                        label: Text(selected ? PlanStrings.selected : PlanStrings.select),
                        style: FilledButton.styleFrom(
                          backgroundColor: selected ? palette.primary : palette.accent,
                          minimumSize: const Size(0, 38),
                          padding: EdgeInsets.symmetric(horizontal: selected ? 12 : 16),
                          textStyle: type.label.copyWith(fontWeight: FontWeight.w700),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
