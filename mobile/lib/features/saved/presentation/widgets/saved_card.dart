import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/media/image_thumb.dart';
import '../../domain/saved_item.dart';
import '../../saved_strings.dart';

/// A saved item: photo (round for a craftsman), the kind in its marketplace colour, name,
/// price and detail line, with View and Remove from Saved underneath. An item that went away stays, marked, so the user can remove it.
class SavedCard extends StatelessWidget {
  const SavedCard({
    super.key,
    required this.item,
    required this.onView,
    required this.onRemove,
    this.removing = false,
  });

  final SavedItem item;

  /// Null when there is no page to open (the item was deleted).
  final VoidCallback? onView;
  final VoidCallback onRemove;

  /// The remove request is in flight.
  final bool removing;

  IconData get _placeholder => switch (item.type) {
    SavedType.listing => Icons.inventory_2_outlined,
    SavedType.product => Icons.chair_outlined,
    SavedType.template => Icons.lightbulb_outline_rounded,
    SavedType.craftsman => Icons.person_outline_rounded,
  };

  /// The marketplace's own colour for the small kind label: timber for materials,
  /// terracotta for products, olive for project ideas and craftsmen.
  Color _kindColor(BuildContext context) {
    final palette = context.palette;
    return switch (item.type) {
      SavedType.listing => palette.timber,
      SavedType.product => palette.accent,
      SavedType.template || SavedType.craftsman => palette.primary,
    };
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final person = item.type == SavedType.craftsman;
    return SurfaceCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ImageThumb(
                url: item.imageUrl,
                size: 92,
                radius: person ? 46 : 14,
                icon: _placeholder,
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      SavedStrings.kind(item.type),
                      style: type.micro.copyWith(
                        fontWeight: FontWeight.w700,
                        color: _kindColor(context),
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      item.title ?? SavedStrings.deleted,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: type.cardTitle.copyWith(color: palette.textStrong),
                    ),
                    if (item.price != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        Formats.money(item.price!),
                        style: type.price.copyWith(fontSize: 16, color: palette.accent),
                      ),
                    ],
                    if (item.subtitle != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        item.subtitle!,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.micro.copyWith(color: palette.textMuted),
                      ),
                    ],
                    if (!item.available) ...[
                      const SizedBox(height: 6),
                      const StatusBadge(
                        label: SavedStrings.unavailable,
                        tone: StatusTone.attention,
                        icon: Icons.error_outline_rounded,
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _CardAction(
                  label: SavedStrings.view(item.type),
                  filled: true,
                  onPressed: onView,
                ),
              ),
              const SizedBox(width: 8),
              _CardAction(
                label: SavedStrings.remove,
                onPressed: removing ? null : onRemove,
                busy: removing,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// The 42 px actions under a saved card: a tonal olive View and a quiet Remove.
class _CardAction extends StatelessWidget {
  const _CardAction({
    required this.label,
    required this.onPressed,
    this.filled = false,
    this.busy = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool filled;
  final bool busy;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final radius = BorderRadius.circular(AppRadii.button);
    return Opacity(
      opacity: onPressed == null && !busy ? 0.5 : 1,
      child: PressScale(
        child: Material(
          color: filled ? palette.selection : palette.tonal,
          shape: RoundedRectangleBorder(borderRadius: radius),
          child: InkWell(
            borderRadius: radius,
            onTap: onPressed,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 42),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                child: Row(
                  mainAxisSize: filled ? MainAxisSize.max : MainAxisSize.min,
                  children: [
                    if (busy) ...[
                      SizedBox.square(
                        dimension: 14,
                        child: CircularProgressIndicator(strokeWidth: 2, color: palette.primary),
                      ),
                      const SizedBox(width: 8),
                    ],
                    Flexible(
                      child: Text(
                        label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: context.type.label.copyWith(
                          fontWeight: FontWeight.w700,
                          height: 1.23,
                          color: filled ? palette.onSelection : palette.textMuted,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
