import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../domain/seller_listing.dart';
import '../../seller_strings.dart';

/// Figma status badge on listings ("✓ Active", "◷ Pending Review", "⊗ Rejected").
class ListingStatusBadge extends StatelessWidget {
  const ListingStatusBadge({super.key, required this.status});

  final ListingStatus status;

  @override
  Widget build(BuildContext context) =>
      StatusBadge(label: status.label, tone: status.tone, icon: status.icon);
}

/// The listing's cover, or a quiet placeholder while it has no photo.
class ListingThumb extends StatelessWidget {
  const ListingThumb({super.key, required this.url, required this.size, this.radius = 10});

  final String? url;
  final double size;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return SizedBox.square(
      dimension: size,
      child: url == null
          ? DecoratedBox(
              decoration: BoxDecoration(
                color: palette.highlight,
                borderRadius: BorderRadius.circular(radius),
              ),
              child: Icon(Icons.image_outlined, color: palette.textSubtle),
            )
          : NetImage(url: url, radius: radius),
    );
  }
}

/// Figma listing row on "Seller Workspace": photo, title, price and status.
class SellerListingRow extends StatelessWidget {
  const SellerListingRow({super.key, required this.listing, required this.onTap});

  final SellerListing listing;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return PressScale(
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 15,
          padding: const EdgeInsets.all(10),
          // On narrow phones the badge moves under the price instead of squeezing the title.
          child: LayoutBuilder(
            builder: (context, box) {
              final narrow = box.maxWidth < 300;
              final badge = ListingStatusBadge(status: listing.status);
              return Row(
                children: [
                  ListingThumb(url: listing.coverUrl, size: 56, radius: 9),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          listing.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.label.copyWith(
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                            color: palette.textStrong,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          SellerStrings.perPiece(listing.price),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.note.copyWith(color: palette.primary),
                        ),
                        if (narrow) ...[const SizedBox(height: 4), badge],
                      ],
                    ),
                  ),
                  if (!narrow) ...[const SizedBox(width: 8), badge],
                ],
              );
            },
          ),
        ),
      ),
    );
  }
}

/// Figma card on "My Material Listings": photo, title, price, stock, status, Edit and the
/// options button, with the admin's reason when the listing was rejected.
class SellerListingCard extends StatelessWidget {
  const SellerListingCard({
    super.key,
    required this.listing,
    required this.onEdit,
    required this.onOptions,
  });

  final SellerListing listing;

  /// Null when the listing cannot be edited in its status.
  final VoidCallback? onEdit;

  /// Null when there is nothing else to do with it.
  final VoidCallback? onOptions;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final l = listing;
    final note = switch (l.status) {
      ListingStatus.rejected when l.rejectionReason != null => (
        SellerStrings.rejectionReason,
        l.rejectionReason!,
      ),
      ListingStatus.draft when l.missingForSubmit.isNotEmpty => (
        null,
        SellerStrings.needs(l.missingForSubmit),
      ),
      _ => null,
    };
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ListingThumb(url: l.coverUrl, size: 88, radius: 10),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const SizedBox(height: 6),
                    Text(
                      l.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      SellerStrings.perPiece(l.price),
                      style: type.headline.copyWith(fontSize: 19, color: palette.primary),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      SellerStrings.available(l.quantity),
                      style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: ListingStatusBadge(status: l.status),
                ),
              ),
              if (onEdit != null)
                _SmallOutlined(
                  onPressed: onEdit!,
                  child: Text(
                    SellerStrings.edit,
                    style: type.label.copyWith(fontWeight: FontWeight.w700),
                  ),
                ),
              if (onOptions != null) ...[
                const SizedBox(width: 8),
                _SmallOutlined(
                  onPressed: onOptions!,
                  tooltip: SellerStrings.moreOptions,
                  child: const Icon(Icons.more_horiz_rounded, size: 20),
                ),
              ],
            ],
          ),
          if (note != null) ...[
            const SizedBox(height: 10),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: note.$1 != null ? palette.sand : palette.highlight,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (note.$1 != null)
                    Text(
                      note.$1!,
                      style: type.micro.copyWith(
                        fontWeight: FontWeight.w700,
                        color: palette.accent,
                      ),
                    ),
                  Text(note.$2, style: type.note.copyWith(color: palette.textStrong)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// The Figma 50 × 38 outlined pill used for "Edit" and "•••".
class _SmallOutlined extends StatelessWidget {
  const _SmallOutlined({required this.onPressed, required this.child, this.tooltip});

  final VoidCallback onPressed;
  final Widget child;
  final String? tooltip;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final button = OutlinedButton(
      onPressed: onPressed,
      style: OutlinedButton.styleFrom(
        foregroundColor: palette.primary,
        minimumSize: const Size(50, 38),
        padding: const EdgeInsets.symmetric(horizontal: 12),
        side: BorderSide(color: palette.line),
        shape: const StadiumBorder(),
      ),
      child: child,
    );
    return tooltip == null ? button : Tooltip(message: tooltip, child: button);
  }
}
