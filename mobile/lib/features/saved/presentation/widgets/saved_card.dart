import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/media/image_thumb.dart';
import '../../domain/saved_item.dart';
import '../../saved_strings.dart';

/// Figma "Saved card": photo, name, price and detail line, with View and Remove from
/// Saved underneath. An item that went away stays, marked, so the user can remove it.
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

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final base = context.type.label.copyWith(height: 1.23);
    return SurfaceCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              ImageThumb(url: item.imageUrl, size: 88, height: 83, icon: _placeholder),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item.title ?? SavedStrings.deleted,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: base.copyWith(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: palette.textStrong,
                      ),
                    ),
                    if (item.price != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        Formats.money(item.price!),
                        style: base.copyWith(
                          fontSize: 17,
                          fontWeight: FontWeight.w700,
                          color: palette.primary,
                        ),
                      ),
                    ],
                    if (item.subtitle != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        item.subtitle!,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: base.copyWith(
                          fontSize: 13,
                          fontWeight: FontWeight.w400,
                          color: palette.textSubtle,
                        ),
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
          const SizedBox(height: 9),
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

/// The 41 px rounded actions under a saved card: ivory for View, cream for Remove.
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
    final radius = BorderRadius.circular(21);
    return Opacity(
      opacity: onPressed == null && !busy ? 0.5 : 1,
      child: PressScale(
        child: Material(
          color: filled ? palette.background : palette.field,
          shape: RoundedRectangleBorder(
            borderRadius: radius,
            side: BorderSide(color: palette.line),
          ),
          child: InkWell(
            borderRadius: radius,
            onTap: onPressed,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 41),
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
                          color: palette.primary,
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
