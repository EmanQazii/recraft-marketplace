import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../saved/presentation/save_button.dart';
import '../../domain/material.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'hero_maybe.dart';
import 'location_line.dart';

/// A material listing as a horizontal card: Figma "Horizontal material card" in carousels
/// ([carousel]) and the results card otherwise. The photo flies to the detail page.
class ListingTile extends StatelessWidget {
  const ListingTile({super.key, required this.listing, required this.onTap, this.carousel = false});

  final Listing listing;
  final VoidCallback onTap;
  final bool carousel;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final dims = Formats.dimensions(listing.lengthMm, listing.widthMm, listing.thicknessMm)!;
    final photo = SizedBox(
      width: carousel ? 80 : 112,
      height: carousel ? 102 : 110,
      // Carousels repeat items shown in the list below, so only list cards fly.
      child: HeroMaybe(
        tag: carousel ? null : 'listing-${listing.id}',
        child: NetImage(url: listing.cover?.thumbUrl, radius: carousel ? 10 : 11),
      ),
    );
    final facts = Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          listing.title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: carousel
              ? type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong)
              : type.label.copyWith(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: palette.textStrong,
                ),
        ),
        const SizedBox(height: 4),
        Text(
          ExploreStrings.perPiece(listing.price),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: type.label.copyWith(
            fontSize: carousel ? 15 : 14,
            fontWeight: carousel ? FontWeight.w500 : FontWeight.w700,
            color: palette.primary,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          carousel ? '$dims · ${listing.quantity} pcs' : dims,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: type.micro.copyWith(
            fontSize: carousel ? 12 : 13,
            color: carousel ? palette.textSubtle : palette.textStrong,
          ),
        ),
        const SizedBox(height: 4),
        if (carousel)
          Text(
            [listing.grade.label, ?listing.seller.city].join('  ·  '),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.micro.copyWith(color: palette.textSubtle),
          )
        else ...[
          Text(
            listing.inStock
                ? '${ExploreStrings.pieces(listing.quantity)} · ${listing.grade.label}'
                : ExploreStrings.soldOut,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.micro.copyWith(fontWeight: FontWeight.w500, color: palette.textStrong),
          ),
          const SizedBox(height: 4),
          LocationLine(city: listing.seller.city, distanceKm: listing.distanceKm),
        ],
      ],
    );

    return Semantics(
      button: true,
      label: '${listing.title}, ${ExploreStrings.perPiece(listing.price)}',
      child: PressScale(
        child: Material(
          color: palette.field,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: palette.line),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: onTap,
            child: Stack(
              children: [
                Padding(
                  padding: const EdgeInsets.all(10),
                  child: Row(
                    crossAxisAlignment: carousel
                        ? CrossAxisAlignment.center
                        : CrossAxisAlignment.start,
                    children: [
                      photo,
                      const SizedBox(width: 12),
                      Expanded(
                        child: Padding(
                          padding: EdgeInsets.only(right: carousel ? 24 : 30),
                          child: facts,
                        ),
                      ),
                    ],
                  ),
                ),
                Positioned(
                  top: 8,
                  right: 8,
                  child: SaveButton(type: ExploreKind.materials.savedType, id: listing.id),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
