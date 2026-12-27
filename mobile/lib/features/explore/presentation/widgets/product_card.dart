import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../saved/presentation/save_button.dart';
import '../../domain/product.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'hero_maybe.dart';

/// A finished product. Products sell on how they look, so the photo leads: a tall photo on
/// a white mat with the heart floating over it, then the name, the price and the category
/// and city underneath, with no card frame around it. A dark badge marks reclaimed pieces.
///
/// [featured] is the wide card of the products band: a landscape photo with the maker and
/// the rating beside the price.
class ProductCard extends StatelessWidget {
  const ProductCard({
    super.key,
    required this.product,
    required this.onTap,
    this.hero = true,
    this.featured = false,
  });

  final Product product;
  final VoidCallback onTap;

  /// Fly the photo to the detail page (off for carousels that repeat the list's items).
  final bool hero;
  final bool featured;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final p = product;
    final radius = BorderRadius.circular(featured ? 22 : 16);
    final photo = Stack(
      fit: StackFit.expand,
      children: [
        DecoratedBox(
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: radius,
            boxShadow: const [
              BoxShadow(color: Color(0x14302F26), blurRadius: 3, offset: Offset(0, 1)),
            ],
          ),
          child: HeroMaybe(
            tag: hero ? 'product-${p.id}' : null,
            child: NetImage(url: p.cover?.thumbUrl, radius: radius.topLeft.x),
          ),
        ),
        Positioned(
          top: featured ? 12 : 8,
          right: featured ? 12 : 8,
          child: DecoratedBox(
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              boxShadow: [BoxShadow(color: Color(0x1F302F26), blurRadius: 3, offset: Offset(0, 1))],
            ),
            child: SaveButton(
              type: ExploreKind.products.savedType,
              id: p.id,
              size: featured ? 38 : 34,
              background: Colors.white.withValues(alpha: 0.94),
            ),
          ),
        ),
        if (p.reclaimed)
          Positioned(
            left: featured ? 12 : 8,
            top: featured ? 12 : null,
            bottom: featured ? null : 8,
            // On the featured card the badge keeps clear of the heart beside it.
            right: featured ? 12 + 38 + 8 : null,
            child: Align(
              alignment: Alignment.centerLeft,
              widthFactor: 1,
              heightFactor: 1,
              child: Tooltip(
                message: ExploreStrings.reclaimedOnly,
                child: _ReclaimedBadge(
                  label: featured && p.reclaimedVerified
                      ? ExploreStrings.reclaimedVerifiedShort
                      : ExploreStrings.reclaimedShort,
                ),
              ),
            ),
          ),
      ],
    );

    final price = Text(
      Formats.money(p.price),
      maxLines: 1,
      style: type.price.copyWith(fontSize: featured ? 18 : 15, color: palette.accent),
    );

    final info = featured
        ? Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      p.category.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.micro.copyWith(
                        fontWeight: FontWeight.w600,
                        color: palette.textSubtle,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      p.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.headline.copyWith(color: palette.textStrong),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      ExploreStrings.madeBy(p.maker.name, p.maker.city),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.note.copyWith(
                        fontWeight: FontWeight.w400,
                        color: palette.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  price,
                  if (p.ratingAvg != null) ...[
                    const SizedBox(height: 4),
                    StarRating(value: p.ratingAvg!, count: p.ratingCount),
                  ],
                ],
              ),
            ],
          )
        : Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                p.title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.bodySmall.copyWith(
                  fontWeight: FontWeight.w600,
                  height: 19 / 14,
                  color: palette.textStrong,
                ),
              ),
              const SizedBox(height: 3),
              price,
              const SizedBox(height: 4),
              Text(
                [p.category.name, ?p.maker.city].join(', '),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
            ],
          );

    return Semantics(
      button: true,
      label: '${p.title}, ${Formats.money(p.price)}',
      child: PressScale(
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: onTap,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // The photo takes whatever height the text leaves.
              Expanded(child: photo),
              Padding(padding: EdgeInsets.fromLTRB(2, featured ? 12 : 10, 2, 0), child: info),
            ],
          ),
        ),
      ),
    );
  }
}

class _ReclaimedBadge extends StatelessWidget {
  const _ReclaimedBadge({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      height: 24,
      padding: const EdgeInsets.fromLTRB(6, 0, 8, 0),
      decoration: BoxDecoration(color: palette.primaryDeep, borderRadius: BorderRadius.circular(7)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.eco_rounded, size: 13, color: palette.sheet),
          const SizedBox(width: 4),
          Flexible(
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: context.type.micro.copyWith(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                color: palette.sheet,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// A mustard star, the rating and the review count: "★ 4.8 (12)".
class StarRating extends StatelessWidget {
  const StarRating({super.key, required this.value, required this.count, this.long = false});

  final double value;
  final int count;

  /// "(12 reviews)" instead of "(12)".
  final bool long;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.star_rounded, size: 15, color: palette.warm),
        const SizedBox(width: 3),
        Text.rich(
          TextSpan(
            children: [
              TextSpan(text: Formats.rating(value)),
              TextSpan(
                text: long ? ' ${ExploreStrings.reviewCount(count)}' : ' ($count)',
                style: type.micro.copyWith(fontWeight: FontWeight.w500, color: palette.textSubtle),
              ),
            ],
          ),
          maxLines: 1,
          style: type.micro.copyWith(
            fontWeight: FontWeight.w700,
            color: palette.textStrong,
            fontFeatures: const [FontFeature.tabularFigures()],
          ),
        ),
      ],
    );
  }
}
