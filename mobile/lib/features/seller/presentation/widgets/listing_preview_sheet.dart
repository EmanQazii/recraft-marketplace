import 'dart:io';

import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../../core/widgets/media/photo_picker.dart';
import '../../seller_strings.dart';

/// What the preview shows, as the buyer would read it.
class ListingPreview {
  const ListingPreview({
    required this.cover,
    required this.title,
    required this.price,
    required this.specs,
    required this.delivery,
    this.description,
  });

  final FormPhoto? cover;
  final String title;
  final int price;
  final String specs;
  final String? description;
  final bool delivery;
}

/// Figma "Seller · Listing preview": the cover, name, price, specifications, description and
/// how the buyer receives it. Completes with true when the seller sends it.
Future<bool> showListingPreview(
  BuildContext context, {
  required ListingPreview preview,
  required String actionLabel,
}) async {
  final sent = await showModalBottomSheet<bool>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) {
      final palette = context.palette;
      final type = context.type;
      final p = preview;
      return ConstrainedBox(
        constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.9),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const SheetTitle(SellerStrings.previewTitle),
                const SizedBox(height: AppSpacing.xs),
                SizedBox(
                  height: 154,
                  width: double.infinity,
                  child: switch (p.cover) {
                    UploadedPhoto(:final url) => NetImage(url: url, radius: 6),
                    PickedPhoto(:final path) => ClipRRect(
                      borderRadius: BorderRadius.circular(6),
                      child: Image.file(
                        File(path),
                        fit: BoxFit.cover,
                        errorBuilder: (context, _, _) =>
                            ColoredBox(color: context.palette.highlight),
                      ),
                    ),
                    null => DecoratedBox(
                      decoration: BoxDecoration(
                        color: palette.highlight,
                        borderRadius: BorderRadius.circular(6),
                      ),
                    ),
                  },
                ),
                const SizedBox(height: AppSpacing.sm),
                Text(
                  p.title,
                  style: type.headline.copyWith(fontSize: 26, color: palette.textStrong),
                ),
                Text(
                  SellerStrings.perPiece(p.price),
                  style: type.headline.copyWith(fontSize: 20, color: palette.primary),
                ),
                const SizedBox(height: 6),
                Text(p.specs, style: type.note.copyWith(color: palette.textSubtle)),
                if (p.description != null) ...[
                  const SizedBox(height: 6),
                  Text(p.description!, style: type.bodySmall.copyWith(color: palette.textStrong)),
                ],
                const SizedBox(height: 8),
                Text(
                  p.delivery
                      ? '${SellerStrings.pickupAvailable} · ${SellerStrings.deliveryAvailable}'
                      : SellerStrings.pickupAvailable,
                  style: type.micro.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
                ),
                Text(
                  SellerStrings.pickupTerms,
                  style: type.micro.copyWith(color: palette.textSubtle),
                ),
                const SizedBox(height: AppSpacing.md),
                AppButton.primary(
                  label: actionLabel,
                  onPressed: () => Navigator.pop(context, true),
                ),
                const SizedBox(height: 10),
                AppButton.secondary(
                  label: SellerStrings.backToListing,
                  onPressed: () => Navigator.pop(context, false),
                ),
              ],
            ),
          ),
        ),
      );
    },
  );
  return sent ?? false;
}
