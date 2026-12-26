import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/coming_soon.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/media/net_image.dart';
import '../../account/application/capabilities_provider.dart';
import '../../chat/chat_strings.dart';
import '../../reviews/application/reviews_providers.dart';
import '../../reviews/presentation/widgets/review_list.dart';
import '../../reviews/reviews_strings.dart';
import '../../saved/presentation/save_button.dart';
import '../application/explore_providers.dart';
import '../domain/craftsman.dart';
import '../domain/search_query.dart';
import '../explore_strings.dart';
import 'widgets/detail_parts.dart';
import 'widgets/location_line.dart';

/// Figma "ReCraft · Craftsman Profile" (166:456) from `GET /craftsmen/{id}`. "Completed
/// projects" becomes the review count, which the backend has; services with their starting
/// prices are added. Contact and Request Quote arrive with Chat and Jobs. A craftsman looking at
/// their own profile sees it as customers do, without the contact, quote and save actions.
class CraftsmanProfileScreen extends ConsumerWidget {
  const CraftsmanProfileScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final ownId = ref.watch(capabilitiesProvider).value?.craftsman.profileId;
    return switch (ref.watch(craftsmanProvider(id))) {
      AsyncData(:final value) => _Profile(craftsman: value, isOwn: ownId == id),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(craftsmanProvider(id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _Profile extends StatelessWidget {
  const _Profile({required this.craftsman, required this.isOwn});

  final Craftsman craftsman;

  /// The signed-in craftsman's own profile.
  final bool isOwn;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final c = craftsman;
    final coverUrl =
        c.cover?.url ??
        (c.portfolio.isNotEmpty && c.portfolio.first.photos.isNotEmpty
            ? c.portfolio.first.photos.first.url
            : null);

    Widget stat(String value, String label) => Expanded(
      child: SurfaceCard(
        padding: const EdgeInsets.all(AppSpacing.sm),
        radius: 12,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(value, style: type.headline.copyWith(fontSize: 20, color: palette.textStrong)),
            const SizedBox(height: 2),
            Text(label, style: type.micro.copyWith(color: palette.textSubtle)),
          ],
        ),
      ),
    );

    return DetailScaffold(
      actions: [if (!isOwn) SaveButton(type: ExploreKind.craftsmen.savedType, id: c.id, size: 44)],
      bottomBar: isOwn
          ? null
          : DetailActionBar(
              secondaryLabel: ExploreStrings.contactCraftsman,
              onSecondary: () => ScaffoldMessenger.of(context)
                ..hideCurrentSnackBar()
                ..showSnackBar(const SnackBar(content: Text(ChatStrings.craftsmanChat))),
              primaryLabel: ExploreStrings.requestQuote,
              onPrimary: () => showComingSoon(context, ExploreStrings.quoteRequests),
            ),
      children: [
        if (isOwn)
          const Padding(
            padding: EdgeInsets.only(bottom: AppSpacing.sm),
            child: Align(
              alignment: AlignmentDirectional.centerStart,
              child: StatusBadge(
                label: ExploreStrings.yourProfile,
                icon: Icons.visibility_outlined,
              ),
            ),
          ),
        SizedBox(
          height: 200,
          child: Hero(
            tag: 'craftsman-${c.id}',
            child: NetImage(url: coverUrl, radius: 15),
          ),
        ),
        const SizedBox(height: AppSpacing.md),
        Row(
          children: [
            InitialsAvatar(name: c.name, size: 54),
            const SizedBox(width: AppSpacing.sm),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    c.name,
                    style: type.title.copyWith(
                      fontSize: 28,
                      height: 1.1,
                      color: palette.textStrong,
                    ),
                  ),
                  if (c.mainSkill != null)
                    Text(c.mainSkill!, style: type.bodySmall.copyWith(color: palette.textSubtle)),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        Wrap(
          spacing: AppSpacing.md,
          runSpacing: AppSpacing.xs,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.star_rounded, size: 18, color: palette.warm),
                const SizedBox(width: 2),
                Text(
                  c.ratingAvg == null
                      ? ExploreStrings.noReviews
                      : '${Formats.rating(c.ratingAvg!)} · ${Formats.count(c.ratingCount, 'review')}',
                  style: type.note.copyWith(color: palette.textStrong),
                ),
              ],
            ),
            LocationLine(city: c.city, distanceKm: c.distanceKm, size: 13),
            StatusBadge(
              label: c.isAvailable ? ExploreStrings.availableNow : ExploreStrings.busy,
              tone: c.isAvailable ? StatusTone.positive : StatusTone.neutral,
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.md),
        Row(
          children: [
            stat(
              c.yearsExperience == null ? '—' : ExploreStrings.years(c.yearsExperience!),
              ExploreStrings.experience,
            ),
            const SizedBox(width: AppSpacing.sm),
            stat('${c.ratingCount}', ExploreStrings.reviews),
          ],
        ),
        if (c.bio != null && c.bio!.trim().isNotEmpty)
          DetailSection(
            title: ExploreStrings.about,
            child: Text(c.bio!, style: type.bodySmall.copyWith(color: palette.textSubtle)),
          ),
        if (c.skills.isNotEmpty)
          DetailSection(
            title: ExploreStrings.specializations,
            child: Wrap(
              spacing: AppSpacing.xs,
              runSpacing: AppSpacing.xs,
              children: [
                for (final skill in c.skills)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    decoration: BoxDecoration(
                      color: palette.highlight,
                      borderRadius: BorderRadius.circular(22),
                    ),
                    child: Text(
                      skill.name,
                      style: type.label.copyWith(fontSize: 13, color: palette.textStrong),
                    ),
                  ),
              ],
            ),
          ),
        if (c.services.isNotEmpty)
          DetailSection(
            title: ExploreStrings.services,
            child: FactRows(
              facts: [
                for (final s in c.services)
                  (s.title, s.basePrice == null ? '' : ExploreStrings.from(s.basePrice!)),
              ],
            ),
          ),
        DetailSection(
          title: ReviewsStrings.reviews,
          child: Consumer(
            builder: (context, ref, _) => ReviewList(
              reviews: ref.watch(craftsmanReviewsProvider(c.id)),
              revieweeName: c.name,
            ),
          ),
        ),
        if (c.portfolio.isNotEmpty)
          DetailSection(
            title: ExploreStrings.portfolio,
            child: SimilarStrip(
              height: 150,
              width: 150,
              children: [
                for (final item in c.portfolio)
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: NetImage(
                          url: item.photos.isEmpty ? null : item.photos.first.thumbUrl,
                          radius: 12,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        item.title,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.micro.copyWith(
                          fontWeight: FontWeight.w500,
                          color: palette.textStrong,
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
