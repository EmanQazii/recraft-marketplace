import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/avatar/initials_avatar.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../domain/craftsman.dart';
import '../../explore_strings.dart';
import 'hero_maybe.dart';
import 'location_line.dart';

/// Figma "Craftsmen Near You" card: portrait, name, main skill, location, rating and years
/// of experience, and "View profile →". A green dot shows who is taking work now.
class CraftsmanCard extends StatelessWidget {
  const CraftsmanCard({super.key, required this.craftsman, required this.onTap, this.hero = true});

  final Craftsman craftsman;
  final VoidCallback onTap;

  /// Fly the portrait to the profile (off for carousels that repeat the list's items).
  final bool hero;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final c = craftsman;
    Widget stat(String value, String label) => Flexible(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.label.copyWith(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: palette.textStrong,
            ),
          ),
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.micro.copyWith(fontSize: 11, color: palette.textSubtle),
          ),
        ],
      ),
    );
    return Semantics(
      button: true,
      label: '${c.name}, ${c.mainSkill ?? ''}',
      child: PressScale(
        child: GestureDetector(
          onTap: onTap,
          child: SurfaceCard(
            radius: 16,
            padding: const EdgeInsets.all(12),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Stack(
                      clipBehavior: Clip.none,
                      children: [
                        HeroMaybe(
                          tag: hero ? 'craftsman-${c.id}' : null,
                          child: SizedBox.square(
                            dimension: 46,
                            child: c.cover == null
                                ? InitialsAvatar(name: c.name)
                                : NetImage(url: c.cover!.thumbUrl, radius: 23),
                          ),
                        ),
                        if (c.isAvailable)
                          Positioned(
                            right: -1,
                            bottom: -1,
                            child: Container(
                              width: 13,
                              height: 13,
                              decoration: BoxDecoration(
                                color: const Color(0xFF4E8A3E),
                                shape: BoxShape.circle,
                                border: Border.all(color: palette.field, width: 2),
                              ),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            c.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.label.copyWith(
                              fontSize: 16,
                              fontWeight: FontWeight.w700,
                              color: palette.textStrong,
                            ),
                          ),
                          if (c.mainSkill != null)
                            Text(
                              c.mainSkill!,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                            ),
                          const SizedBox(height: 2),
                          LocationLine(city: c.city, distanceKm: c.distanceKm),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Row(
                        children: [
                          Icon(Icons.star_rounded, size: 16, color: palette.warm),
                          const SizedBox(width: 2),
                          stat(
                            c.ratingAvg == null ? '—' : Formats.rating(c.ratingAvg!),
                            Formats.count(c.ratingCount, 'review'),
                          ),
                        ],
                      ),
                    ),
                    Expanded(
                      child: Row(
                        children: [
                          stat(
                            c.yearsExperience == null ? '—' : '${c.yearsExperience} yrs',
                            ExploreStrings.experience.toLowerCase(),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      ExploreStrings.viewProfile,
                      style: type.label.copyWith(fontSize: 13, color: palette.accent),
                    ),
                    const SizedBox(width: 4),
                    Icon(Icons.arrow_forward_rounded, size: 15, color: palette.accent),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
