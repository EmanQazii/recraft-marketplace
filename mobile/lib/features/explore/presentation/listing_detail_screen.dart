import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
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
import 'widgets/plank_diagram.dart';
import 'widgets/similar_items.dart';

/// Material details from `GET /listings/{id}`: photos edge to edge, then the type, name,
/// price and stock, the size of one piece drawn as a plank with its specifications, the
/// description, the seller and their reviews. Contact Seller and Add to Items stay fixed at
/// the bottom.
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
      gallery: PhotoGallery(photos: l.photos, heroTag: 'listing-${l.id}', bleed: true),
      actions: [
        SaveButton(
          type: ExploreKind.materials.savedType,
          id: l.id,
          size: 40,
          background: Colors.transparent,
        ),
      ],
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
        DetailIdentity(
          eyebrow: l.typeName,
          eyebrowColor: palette.timber,
          title: l.title,
          price: ExploreStrings.perPiece(l.price),
          badge: l.isOwn
              ? ExploreStrings.yourListing
              : l.inStock
              ? ExploreStrings.available(l.quantity)
              : ExploreStrings.soldOut,
          badgeMuted: !l.inStock || l.isOwn,
        ),
        DetailPanel(
          title: ExploreStrings.materialDetails,
          leading: Icon(Icons.straighten_rounded, size: 18, color: palette.timber),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              PlankDiagram(lengthMm: l.lengthMm, widthMm: l.widthMm, thicknessMm: l.thicknessMm),
              const SizedBox(height: 6),
              FactTiles(
                facts: [
                  (
                    ExploreStrings.dimensions,
                    Formats.dimensions(l.lengthMm, l.widthMm, l.thicknessMm)!,
                  ),
                  (ExploreStrings.quantity, ExploreStrings.pieces(l.quantity)),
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
            ],
          ),
        ),
        if (l.description != null && l.description!.trim().isNotEmpty)
          DetailSection(
            title: ExploreStrings.description,
            child: Text(
              l.description!,
              style: type.bodySmall.copyWith(height: 22 / 14, color: palette.textMuted),
            ),
          ),
        DetailSection(
          title: ExploreStrings.seller,
          child: PartyCard(
            name: l.seller.name,
            lines: [
              LocationLine(city: l.seller.city, distanceKm: l.distanceKm, size: 13),
              if (l.withinDeliveryRadius ?? false)
                Text(
                  ExploreStrings.deliversToYou,
                  style: type.micro.copyWith(color: palette.primary, fontWeight: FontWeight.w600),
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
