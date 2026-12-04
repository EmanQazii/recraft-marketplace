import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../saved/presentation/save_button.dart';
import '../../domain/product.dart';
import '../../domain/search_query.dart';
import 'hero_maybe.dart';
import 'location_line.dart';

/// Figma product card: photo with the heart, title, price, category and the maker's city.
/// A small leaf marks products made from reclaimed material.
class ProductCard extends StatelessWidget {
  const ProductCard({super.key, required this.product, required this.onTap, this.hero = true});

  final Product product;
  final VoidCallback onTap;

  /// Fly the photo to the detail page (off for carousels that repeat the list's items).
  final bool hero;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Semantics(
      button: true,
      label: '${product.title}, ${Formats.money(product.price)}',
      child: PressScale(
        child: Material(
          color: const Color(0xFFFFFCF6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: const BorderSide(color: Color(0xFFD9C3A5)),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(6),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // The photo takes whatever height the text leaves.
                  Expanded(
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        HeroMaybe(
                          tag: hero ? 'product-${product.id}' : null,
                          child: NetImage(url: product.cover?.thumbUrl, radius: 12),
                        ),
                        Positioned(
                          top: 6,
                          right: 6,
                          child: SaveButton(
                            type: ExploreKind.products.savedType,
                            id: product.id,
                            size: 28,
                          ),
                        ),
                        if (product.reclaimed)
                          Positioned(
                            left: 6,
                            bottom: 6,
                            child: Tooltip(
                              message: 'Made from reclaimed material',
                              child: CircleAvatar(
                                radius: 12,
                                backgroundColor: palette.field,
                                child: Icon(Icons.eco_rounded, size: 15, color: palette.primary),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(6, 8, 6, 4),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          product.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          Formats.money(product.price),
                          maxLines: 1,
                          style: type.label.copyWith(
                            fontSize: 19,
                            fontWeight: FontWeight.w700,
                            color: palette.primary,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          product.category.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                        ),
                        const SizedBox(height: 4),
                        LocationLine(city: product.maker.city, distanceKm: product.distanceKm),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
