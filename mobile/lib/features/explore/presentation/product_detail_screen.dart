import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/surfaces/textures.dart';
import '../../chat/domain/conversation.dart';
import '../../chat/presentation/open_chat.dart';
import '../../purchasing/domain/cart_item.dart';
import '../../purchasing/presentation/add_to_items.dart';
import '../../reviews/application/reviews_providers.dart';
import '../../reviews/presentation/widgets/review_list.dart';
import '../../reviews/reviews_strings.dart';
import '../../saved/presentation/save_button.dart';
import '../application/explore_providers.dart';
import '../domain/product.dart';
import '../domain/search_query.dart';
import '../explore_strings.dart';
import 'widgets/detail_parts.dart';
import 'widgets/explore_navigation.dart';
import 'widgets/location_line.dart';
import 'widgets/similar_items.dart';

/// Figma "ReCraft · Product Details" (166:453) from `GET /products/{id}`, plus the
/// reclaimed-material tag and the safety note the backend returns. The maker row opens
/// their profile.
class ProductDetailScreen extends ConsumerWidget {
  const ProductDetailScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return switch (ref.watch(productProvider(id))) {
      AsyncData(:final value) => _ProductDetail(product: value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(productProvider(id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _ProductDetail extends ConsumerWidget {
  const _ProductDetail({required this.product});

  final Product product;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final p = product;
    final material = !p.reclaimed
        ? null
        : p.reclaimedVerified
        ? ExploreStrings.reclaimedVerified
        : ExploreStrings.reclaimed;
    return DetailScaffold(
      gallery: PhotoGallery(photos: p.photos, heroTag: 'product-${p.id}', bleed: true),
      actions: [
        SaveButton(
          type: ExploreKind.products.savedType,
          id: p.id,
          size: 40,
          background: Colors.transparent,
        ),
      ],
      bottomBar: p.isOwn
          ? null
          : DetailActionBar(
              secondaryLabel: ExploreStrings.contactMaker,
              onSecondary: () => openChat(context, ref, ChatContext.product, p.id),
              primaryLabel: ExploreStrings.requestProduct,
              onPrimary: p.inStock
                  ? () => addToItems(context, ref, CartItem.fromProduct(p), open: true)
                  : null,
            ),
      children: [
        DetailIdentity(
          eyebrow: p.category.name,
          title: p.title,
          price: Formats.money(p.price),
          badge: p.inStock ? ExploreStrings.available(p.quantity) : ExploreStrings.soldOut,
          badgeMuted: !p.inStock,
        ),
        DetailSection(
          title: ExploreStrings.productDetails,
          child: FactTiles(
            facts: [
              (ExploreStrings.category, p.category.name),
              (
                ExploreStrings.dimensions,
                Formats.dimensions(p.lengthMm, p.widthMm, p.heightMm) ?? ExploreStrings.notListed,
              ),
              (ExploreStrings.material, material ?? ExploreStrings.notListed),
              if (p.reusedKg != null)
                ('Reused', '${p.reusedKg!.toStringAsFixed(1)} kg of material'),
              (
                ExploreStrings.delivery,
                p.deliveryAvailable ? ExploreStrings.deliveryYes : ExploreStrings.deliveryNo,
              ),
            ],
          ),
        ),
        if (p.description != null && p.description!.trim().isNotEmpty)
          DetailSection(
            title: ExploreStrings.description,
            child: Text(
              p.description!,
              style: type.bodySmall.copyWith(height: 22 / 14, color: palette.textMuted),
            ),
          ),
        DetailSection(
          title: ExploreStrings.maker,
          // The maker sits on cane, the products signature.
          child: TexturedFill(
            color: palette.accentTint,
            texture: SurfaceTexture.cane,
            ink: palette.accent,
            strength: 0.8,
            borderRadius: BorderRadius.circular(AppRadii.card),
            child: Material(
              type: MaterialType.transparency,
              child: InkWell(
                onTap: () => context.openCraftsman(p.maker.id),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(3),
                        decoration: BoxDecoration(color: palette.surface, shape: BoxShape.circle),
                        child: InitialsAvatar(name: p.maker.name, size: 44),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              p.maker.name,
                              style: type.label.copyWith(
                                fontSize: 15,
                                fontWeight: FontWeight.w700,
                                color: palette.textStrong,
                              ),
                            ),
                            const SizedBox(height: 4),
                            LocationLine(city: p.maker.city, distanceKm: p.distanceKm, size: 13),
                          ],
                        ),
                      ),
                      if (p.maker.ratingAvg != null) ...[
                        Icon(Icons.star_rounded, size: 18, color: palette.warm),
                        Text(
                          Formats.rating(p.maker.ratingAvg!),
                          style: type.label.copyWith(
                            fontWeight: FontWeight.w700,
                            color: palette.textStrong,
                          ),
                        ),
                      ],
                      Icon(Icons.chevron_right_rounded, color: palette.onAccentTint),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
        if (p.safetyNote != null)
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.md),
            child: Container(
              padding: const EdgeInsets.all(AppSpacing.sm),
              decoration: BoxDecoration(
                color: palette.mustardTint,
                borderRadius: BorderRadius.circular(AppRadii.field),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.info_outline_rounded, size: 18, color: palette.onMustardTint),
                  const SizedBox(width: AppSpacing.xs),
                  Expanded(
                    child: Text(
                      p.safetyNote!,
                      style: type.micro.copyWith(color: palette.textStrong),
                    ),
                  ),
                ],
              ),
            ),
          ),
        DetailSection(
          title: ReviewsStrings.reviews,
          child: ReviewList(
            reviews: ref.watch(productReviewsProvider(p.id)),
            revieweeName: p.maker.name,
          ),
        ),
        const SizedBox(height: AppSpacing.lg),
        SimilarItems(
          query: SearchQuery(kind: ExploreKind.products, category: p.category.slug),
          excludeId: p.id,
          idOf: (item) => (item as Product).id,
        ),
      ],
    );
  }
}
