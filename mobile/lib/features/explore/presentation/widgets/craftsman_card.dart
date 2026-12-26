import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/avatar/initials_avatar.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../../core/widgets/surfaces/textures.dart';
import '../../domain/craftsman.dart';
import '../../explore_strings.dart';
import 'hero_maybe.dart';
import 'product_card.dart' show StarRating;

/// A craftsman. Craftsmen are people, not stock, so the card is a profile: portrait with a
/// green dot when they are taking work, name, main skill and years, rating and distance,
/// their skills as olive tags, and "View profile".
///
/// [rail] is the small card of the "highly rated" rail: a dark pegboard strip with the
/// portrait hanging from it.
class CraftsmanCard extends StatelessWidget {
  const CraftsmanCard({
    super.key,
    required this.craftsman,
    required this.onTap,
    this.hero = true,
    this.rail = false,
  });

  final Craftsman craftsman;
  final VoidCallback onTap;

  /// Fly the portrait to the profile (off for carousels that repeat the list's items).
  final bool hero;
  final bool rail;

  @override
  Widget build(BuildContext context) {
    final c = craftsman;
    return Semantics(
      button: true,
      label: '${c.name}, ${c.mainSkill ?? ''}',
      child: PressScale(
        child: GestureDetector(
          onTap: onTap,
          child: rail ? _Rail(craftsman: c) : _Full(craftsman: c, hero: hero),
        ),
      ),
    );
  }
}

Widget _portrait(Craftsman c, double size) => SizedBox.square(
  dimension: size,
  child: c.cover == null
      ? InitialsAvatar(name: c.name, size: size)
      : NetImage(url: c.cover!.thumbUrl, radius: size / 2),
);

class _Full extends StatelessWidget {
  const _Full({required this.craftsman, required this.hero});

  final Craftsman craftsman;
  final bool hero;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final c = craftsman;
    Widget tag(String label, {bool warm = false}) => Container(
      height: 26,
      padding: const EdgeInsets.symmetric(horizontal: 10),
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: warm ? palette.accentTint : palette.selection,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        label,
        style: type.micro.copyWith(
          fontWeight: FontWeight.w600,
          color: warm ? palette.onAccentTint : palette.primaryDeep,
        ),
      ),
    );
    final tags = [
      for (final s in c.skills.take(3)) tag(s.name),
      if (c.offersDelivery) tag(ExploreStrings.delivers, warm: true),
    ];
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(AppSpacing.card),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(22),
        boxShadow: AppShadows.soft,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Stack(
                clipBehavior: Clip.none,
                children: [
                  HeroMaybe(tag: hero ? 'craftsman-${c.id}' : null, child: _portrait(c, 60)),
                  if (c.isAvailable)
                    Positioned(
                      right: 1,
                      bottom: 1,
                      child: Tooltip(
                        message: ExploreStrings.availableOnly,
                        child: Container(
                          width: 14,
                          height: 14,
                          decoration: BoxDecoration(
                            color: palette.success,
                            shape: BoxShape.circle,
                            border: Border.all(color: palette.surface, width: 3),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      c.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.cardTitle.copyWith(
                        fontSize: 16,
                        height: 21 / 16,
                        color: palette.textStrong,
                      ),
                    ),
                    if (c.mainSkill != null) ...[
                      const SizedBox(height: 2),
                      Text(
                        ExploreStrings.skillYears(c.mainSkill!, c.yearsExperience),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.note.copyWith(
                          fontWeight: FontWeight.w600,
                          color: palette.primaryDeep,
                        ),
                      ),
                    ],
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        if (c.ratingAvg != null) ...[
                          StarRating(value: c.ratingAvg!, count: c.ratingCount, long: true),
                          const SizedBox(width: 10),
                        ],
                        Flexible(child: _Distance(craftsman: c)),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
          if (tags.isNotEmpty) ...[
            const SizedBox(height: 12),
            Wrap(spacing: 6, runSpacing: 6, children: tags),
          ],
          const SizedBox(height: 14),
          Container(
            height: 44,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: palette.tonal,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              ExploreStrings.viewProfile,
              style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.textStrong),
            ),
          ),
        ],
      ),
    );
  }
}

class _Distance extends StatelessWidget {
  const _Distance({required this.craftsman});

  final Craftsman craftsman;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final c = craftsman;
    final text = c.distanceKm != null
        ? Formats.distance(c.distanceKm!)
        : c.city ?? ExploreStrings.locationNotListed;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        AppIcon(AppAssets.iconPin, size: 14, color: palette.textMuted),
        const SizedBox(width: 3),
        Flexible(
          child: Text(
            text,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: context.type.micro.copyWith(color: palette.textMuted),
          ),
        ),
      ],
    );
  }
}

class _Rail extends StatelessWidget {
  const _Rail({required this.craftsman});

  final Craftsman craftsman;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final c = craftsman;
    return Container(
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(AppRadii.card),
        boxShadow: AppShadows.raised,
      ),
      child: Stack(
        children: [
          Positioned(
            left: 0,
            right: 0,
            top: 0,
            height: 52,
            child: TexturedFill(
              color: palette.primaryDeep,
              texture: SurfaceTexture.pegboard,
              dark: true,
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 16, 12, 14),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  padding: const EdgeInsets.all(4),
                  decoration: BoxDecoration(color: palette.surface, shape: BoxShape.circle),
                  child: _portrait(c, 68),
                ),
                const SizedBox(height: 4),
                Text(
                  c.name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  textAlign: TextAlign.center,
                  style: type.bodySmall.copyWith(
                    fontWeight: FontWeight.w700,
                    height: 19 / 14,
                    color: palette.textStrong,
                  ),
                ),
                if (c.mainSkill != null) ...[
                  const SizedBox(height: 2),
                  Text(
                    c.mainSkill!,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    textAlign: TextAlign.center,
                    style: type.micro.copyWith(
                      fontWeight: FontWeight.w600,
                      color: palette.primaryDeep,
                    ),
                  ),
                ],
                const SizedBox(height: 8),
                if (c.ratingAvg != null)
                  StarRating(value: c.ratingAvg!, count: c.ratingCount)
                else
                  _Distance(craftsman: c),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
