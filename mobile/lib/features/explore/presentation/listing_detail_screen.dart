import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../chat/domain/conversation.dart';
import '../../chat/presentation/open_chat.dart';
import '../../purchasing/application/cart_controller.dart';
import '../../purchasing/domain/cart_item.dart';
import '../../purchasing/presentation/add_to_items.dart';
import '../../reviews/application/reviews_providers.dart';
import '../../reviews/presentation/widgets/review_list.dart';
import '../../saved/presentation/save_button.dart';
import '../application/explore_providers.dart';
import '../domain/material.dart';
import '../domain/search_query.dart';
import '../explore_strings.dart';
import 'widgets/detail_parts.dart';
import 'widgets/location_line.dart';
import 'widgets/similar_items.dart';

/// Figma "ReCraft · Material Details" (166:447) from `GET /listings/{id}`. Contact Seller
/// (Chat) and Add to Items (Purchasing) arrive with their phases.
class ListingDetailScreen extends ConsumerWidget {
  const ListingDetailScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return switch (ref.watch(listingProvider(id))) {
      AsyncData(:final value) => _ListingDetail(listing: value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(listingProvider(id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _ListingDetail extends ConsumerWidget {
  const _ListingDetail({required this.listing});

  final Listing listing;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final l = listing;
    final inCart = ref.watch(
      cartProvider.select((items) => items.any((i) => i.key == 'listing:${l.id}')),
    );
    return DetailScaffold(
      actions: [SaveButton(type: ExploreKind.materials.savedType, id: l.id, size: 44)],
      bottomBar: l.isOwn
          ? null
          : DetailActionBar(
              secondaryLabel: ExploreStrings.contactSeller,
              onSecondary: () => openChat(context, ref, ChatContext.listing, l.id),
              primaryLabel: inCart ? ExploreStrings.viewItems : ExploreStrings.addToItems,
              onPrimary: !l.inStock
                  ? null
                  : inCart
                  ? () => openSelectedItems(context)
                  : () => addToItems(context, ref, CartItem.fromListing(l)),
            ),
      children: [
        PhotoGallery(photos: l.photos, heroTag: 'listing-${l.id}'),
        DetailIdentity(
          title: l.title,
          price: ExploreStrings.perPiece(l.price),
          badge: l.isOwn
              ? ExploreStrings.yourListing
              : l.inStock
              ? ExploreStrings.available(l.quantity)
              : ExploreStrings.soldOut,
          badgeMuted: !l.inStock || l.isOwn,
        ),
        DetailSection(
          title: ExploreStrings.materialDetails,
          child: FactRows(
            facts: [
              (
                ExploreStrings.dimensions,
                Formats.dimensions(l.lengthMm, l.widthMm, l.thicknessMm)!,
              ),
              (ExploreStrings.quantity, ExploreStrings.pieces(l.quantity)),
              (ExploreStrings.condition, l.grade.label),
              (ExploreStrings.type, l.typeName),
              if (l.colour != null) (ExploreStrings.colour, l.colour!),
              if (l.finish != null) (ExploreStrings.finish, l.finish!),
              if (l.weightKg != null)
                (ExploreStrings.weight, '${l.weightKg!.toStringAsFixed(1)} kg / piece'),
              (
                ExploreStrings.delivery,
                l.deliveryAvailable ? ExploreStrings.deliveryYes : ExploreStrings.deliveryNo,
              ),
            ],
          ),
        ),
        if (l.description != null && l.description!.trim().isNotEmpty)
          DetailSection(
            title: ExploreStrings.description,
            child: Text(l.description!, style: type.bodySmall.copyWith(color: palette.textSubtle)),
          ),
        DetailSection(
          title: ExploreStrings.seller,
          child: Row(
            children: [
              AppIcon(AppAssets.iconStore, size: 25, color: palette.textStrong),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l.seller.name,
                      style: type.label.copyWith(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: palette.textStrong,
                      ),
                    ),
                    const SizedBox(height: 4),
                    LocationLine(city: l.seller.city, distanceKm: l.distanceKm, size: 13),
                    if (l.withinDeliveryRadius ?? false) ...[
                      const SizedBox(height: 4),
                      Text(
                        ExploreStrings.deliversToYou,
                        style: type.micro.copyWith(
                          color: palette.primary,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
        if (l.distanceKm != null && l.distanceNote != null)
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.xs),
            child: Text(l.distanceNote!, style: type.micro.copyWith(color: palette.textSubtle)),
          ),
        DetailSection(
          title: ExploreStrings.sellerReviews,
          child: ReviewList(
            reviews: ref.watch(sellerReviewsProvider(l.seller.id)),
            revieweeName: l.seller.name,
          ),
        ),
        const SizedBox(height: AppSpacing.lg),
        SimilarItems(
          query: SearchQuery(kind: ExploreKind.materials, typeId: l.typeId),
          excludeId: l.id,
          idOf: (item) => (item as Listing).id,
        ),
      ],
    );
  }
}
