import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../saved/presentation/save_button.dart';
import '../../domain/material.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'hero_maybe.dart';
import 'location_line.dart';

/// A material listing. Materials are judged by their specifications, so the card leads with
/// the type, the price per piece and a length / width / thickness strip, then stock and
/// distance. The photo sits on a little stack of boards, the materials signature.
///
/// [compact] is the vertical card of the "just listed" rail; otherwise it is the full-width
/// results card. Only the results card flies its photo to the detail page.
class MaterialCard extends StatelessWidget {
  const MaterialCard({super.key, required this.listing, required this.onTap, this.compact = false});

  final Listing listing;
  final VoidCallback onTap;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final radius = BorderRadius.circular(compact ? 18 : AppRadii.card);
    return Semantics(
      button: true,
      label: '${listing.title}, ${ExploreStrings.perPiece(listing.price)}',
      child: PressScale(
        child: Material(
          color: palette.surface,
          borderRadius: radius,
          shadowColor: const Color(0x40302F26),
          elevation: 0.6,
          child: InkWell(
            borderRadius: radius,
            onTap: onTap,
            child: compact ? _Compact(listing: listing) : _Full(listing: listing),
          ),
        ),
      ),
    );
  }
}

class _Full extends StatelessWidget {
  const _Full({required this.listing});

  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final l = listing;
    return Padding(
      padding: const EdgeInsets.fromLTRB(10, 14, 10, 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _BoardStack(
            width: 104,
            height: 124,
            radius: 14,
            child: HeroMaybe(
              tag: 'listing-${l.id}',
              child: NetImage(url: l.cover?.thumbUrl, radius: 14),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l.typeName,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.micro.copyWith(
                              fontWeight: FontWeight.w600,
                              color: palette.timber,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            l.title,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.cardTitle.copyWith(color: palette.textStrong),
                          ),
                        ],
                      ),
                    ),
                    Transform.translate(
                      offset: const Offset(4, -4),
                      child: SaveButton(
                        type: ExploreKind.materials.savedType,
                        id: l.id,
                        background: Colors.transparent,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                MaterialPrice(price: l.price),
                const SizedBox(height: 8),
                _SpecStrip(listing: l),
                const SizedBox(height: 8),
                // Stock and distance share a line, and the distance drops below on
                // narrow phones.
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: AppSpacing.xs,
                  runSpacing: 4,
                  children: [
                    _Stock(listing: l),
                    LocationLine(city: l.seller.city, distanceKm: l.distanceKm, size: 12),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Compact extends StatelessWidget {
  const _Compact({required this.listing});

  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final l = listing;
    final dims = Formats.dimensions(l.lengthMm, l.widthMm, l.thicknessMm);
    return Padding(
      padding: const EdgeInsets.fromLTRB(6, 12, 6, 6),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: _BoardStack(radius: 13, child: NetImage(url: l.cover?.thumbUrl, radius: 13)),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(6, 10, 6, 6),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l.title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.bodySmall.copyWith(
                    fontWeight: FontWeight.w600,
                    height: 19 / 14,
                    color: palette.textStrong,
                  ),
                ),
                const SizedBox(height: 4),
                MaterialPrice(price: l.price, size: 16),
                if (dims != null) ...[
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      Icon(Icons.straighten_rounded, size: 14, color: palette.timber),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          dims,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(
                            color: palette.textMuted,
                            fontFeatures: const [FontFeature.tabularFigures()],
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// "PKR 180 / piece": the price in the price style, the unit small and quiet.
class MaterialPrice extends StatelessWidget {
  const MaterialPrice({super.key, required this.price, this.size = 17});

  final int price;
  final double size;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Text.rich(
      TextSpan(
        children: [
          TextSpan(text: Formats.money(price)),
          TextSpan(
            text: ' ${ExploreStrings.perUnit}',
            style: type.micro.copyWith(fontWeight: FontWeight.w500, color: palette.textSubtle),
          ),
        ],
      ),
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      style: type.price.copyWith(fontSize: size, color: palette.accent),
    );
  }
}

/// Length, width and thickness side by side on a tonal strip.
class _SpecStrip extends StatelessWidget {
  const _SpecStrip({required this.listing});

  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    Widget cell(String label, int mm, {bool first = false}) => Expanded(
      child: DecoratedBox(
        decoration: BoxDecoration(
          border: first
              ? null
              : Border(left: BorderSide(color: palette.textStrong.withValues(alpha: 0.08))),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                maxLines: 1,
                style: type.micro.copyWith(fontSize: 10, height: 1.3, color: palette.textSubtle),
              ),
              Text(
                '${Formats.inches(mm)} in',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.micro.copyWith(
                  fontWeight: FontWeight.w700,
                  color: palette.textStrong,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ],
          ),
        ),
      ),
    );
    return DecoratedBox(
      decoration: BoxDecoration(color: palette.tonal, borderRadius: BorderRadius.circular(10)),
      child: Row(
        children: [
          cell(ExploreStrings.lengthShort, listing.lengthMm, first: true),
          cell(ExploreStrings.widthShort, listing.widthMm),
          cell(ExploreStrings.thickShort, listing.thicknessMm),
        ],
      ),
    );
  }
}

/// "8 in stock" in green, "Last 2" in mustard, or "Sold out".
class _Stock extends StatelessWidget {
  const _Stock({required this.listing});

  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final l = listing;
    final (text, color) = !l.inStock
        ? (ExploreStrings.soldOut, palette.danger)
        : l.quantity <= 2
        ? (ExploreStrings.lastFew(l.quantity), palette.onMustardTint)
        : (ExploreStrings.inStock(l.quantity), palette.success);
    return Text(
      text,
      maxLines: 1,
      style: context.type.micro.copyWith(fontWeight: FontWeight.w600, color: color),
    );
  }
}

/// A photo resting on two boards that peek out above it.
class _BoardStack extends StatelessWidget {
  const _BoardStack({required this.child, required this.radius, this.width, this.height});

  final Widget child;
  final double radius;
  final double? width;
  final double? height;

  @override
  Widget build(BuildContext context) {
    Widget board(double inset, double top, Color color) => Positioned(
      left: inset,
      right: inset,
      top: top,
      height: 12,
      child: DecoratedBox(
        decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(radius)),
      ),
    );
    return SizedBox(
      width: width,
      height: height,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          board(8, -8, const Color(0xFFD9C092)),
          board(4, -4, const Color(0xFFE5CFA2)),
          Positioned.fill(child: child),
        ],
      ),
    );
  }
}
