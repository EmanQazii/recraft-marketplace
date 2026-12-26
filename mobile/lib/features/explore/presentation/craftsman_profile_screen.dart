import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/feedback/coming_soon.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/media/net_image.dart';
import '../../../core/widgets/surfaces/textures.dart';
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

    Widget stat(Widget value, String label, {bool first = false}) => Expanded(
      child: DecoratedBox(
        decoration: BoxDecoration(
          border: first
              ? null
              : Border(left: BorderSide(color: palette.textStrong.withValues(alpha: 0.08))),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 14),
          child: Column(
            children: [
              DefaultTextStyle.merge(
                style: type.price.copyWith(fontSize: 20, color: palette.textStrong),
                child: value,
              ),
              const SizedBox(height: 2),
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
            ],
          ),
        ),
      ),
    );

    // Dark pegboard, the craftsmen signature, with the portrait hanging off its edge.
    final top = MediaQuery.paddingOf(context).top;
    final header = SizedBox(
      height: top + 168 + 52,
      child: Stack(
        children: [
          Positioned(
            left: 0,
            right: 0,
            top: 0,
            height: top + 168,
            child: TexturedFill(
              color: palette.primaryDeep,
              texture: SurfaceTexture.pegboard,
              dark: true,
            ),
          ),
          Positioned(
            left: AppSpacing.pageGutter,
            right: AppSpacing.pageGutter,
            bottom: 0,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Container(
                  padding: const EdgeInsets.all(5),
                  decoration: BoxDecoration(
                    color: palette.background,
                    shape: BoxShape.circle,
                    boxShadow: const [
                      BoxShadow(color: Color(0x1A302F26), blurRadius: 14, offset: Offset(0, 4)),
                    ],
                  ),
                  child: Hero(
                    tag: 'craftsman-${c.id}',
                    child: SizedBox.square(
                      dimension: 104,
                      child: coverUrl == null
                          ? InitialsAvatar(name: c.name, size: 104)
                          : NetImage(url: coverUrl, radius: 52),
                    ),
                  ),
                ),
                const Spacer(),
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: StatusBadge(
                    label: c.isAvailable ? ExploreStrings.availableNow : ExploreStrings.busy,
                    tone: c.isAvailable ? StatusTone.positive : StatusTone.neutral,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );

    return DetailScaffold(
      gallery: header,
      sheet: false,
      actions: [
        if (!isOwn)
          SaveButton(
            type: ExploreKind.craftsmen.savedType,
            id: c.id,
            size: 40,
            background: Colors.transparent,
          ),
      ],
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
        const SizedBox(height: 14),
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
        Text(c.name, style: type.title.copyWith(color: palette.textStrong)),
        if (c.mainSkill != null || c.city != null) ...[
          const SizedBox(height: 4),
          Text(
            c.mainSkill == null ? c.city! : ExploreStrings.skillIn(c.mainSkill!, c.city),
            style: type.body.copyWith(fontWeight: FontWeight.w600, color: palette.primaryDeep),
          ),
        ],
        const SizedBox(height: 18),
        DecoratedBox(
          decoration: BoxDecoration(
            color: palette.surface,
            borderRadius: BorderRadius.circular(18),
            boxShadow: AppShadows.soft,
          ),
          child: Row(
            children: [
              stat(
                c.ratingAvg == null
                    ? const Text('—')
                    : Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.star_rounded, size: 20, color: palette.warm),
                          const SizedBox(width: 3),
                          Text(Formats.rating(c.ratingAvg!)),
                        ],
                      ),
                c.ratingAvg == null
                    ? ExploreStrings.noReviews
                    : Formats.count(c.ratingCount, 'review'),
                first: true,
              ),
              stat(
                Text(c.yearsExperience == null ? '—' : ExploreStrings.years(c.yearsExperience!)),
                ExploreStrings.experience,
              ),
              stat(
                Text(c.distanceKm == null ? '${c.ratingCount}' : Formats.distance(c.distanceKm!)),
                c.distanceKm == null ? ExploreStrings.reviews : ExploreStrings.fromYou,
              ),
            ],
          ),
        ),
        if (c.bio != null && c.bio!.trim().isNotEmpty)
          DetailSection(
            title: ExploreStrings.about,
            child: Text(
              c.bio!,
              style: type.body.copyWith(height: 24 / 15, color: palette.textMuted),
            ),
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
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                    decoration: BoxDecoration(
                      color: palette.selection,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      skill.name,
                      style: type.label.copyWith(fontSize: 13, color: palette.primaryDeep),
                    ),
                  ),
              ],
            ),
          ),
        if (c.services.isNotEmpty)
          DetailSection(
            title: ExploreStrings.services,
            child: Column(
              children: [
                for (final s in c.services)
                  Container(
                    margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    decoration: BoxDecoration(
                      color: palette.surface,
                      borderRadius: BorderRadius.circular(AppRadii.md),
                      boxShadow: AppShadows.soft,
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 40,
                          height: 40,
                          decoration: BoxDecoration(
                            color: palette.timberTint,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Icon(Icons.handyman_outlined, size: 20, color: palette.timber),
                        ),
                        const SizedBox(width: AppSpacing.sm),
                        Expanded(
                          child: Text(
                            s.title,
                            style: type.cardTitle.copyWith(color: palette.textStrong),
                          ),
                        ),
                        if (s.basePrice != null)
                          Text(
                            ExploreStrings.from(s.basePrice!),
                            style: type.label.copyWith(
                              fontWeight: FontWeight.w700,
                              color: palette.accent,
                            ),
                          ),
                      ],
                    ),
                  ),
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
