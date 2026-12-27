import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../purchasing/application/delivery_location.dart';
import '../../../purchasing/presentation/widgets/delivery_location_card.dart';
import '../../../purchasing/presentation/widgets/location_sheet.dart';
import '../../plan_strings.dart';

/// Where a plan's materials go. With no saved location it is the card that sets one, so the
/// buyer never has to leave the plan; after that, one line with "Change". [body] says why the
/// location is needed on this screen.
class PlanLocation extends ConsumerWidget {
  const PlanLocation({super.key, required this.body, this.onSaved});

  final String body;
  final VoidCallback? onSaved;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final location = ref.watch(deliveryLocationProvider);
    final saved = location.value;
    if (saved == null && location.isLoading) return const SizedBox.shrink();
    return AnimatedSize(
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      alignment: Alignment.topCenter,
      child: saved == null
          ? DeliveryLocationCard(
              emptyTitle: PlanStrings.addLocation,
              emptyBody: body,
              onSaved: onSaved,
            )
          : _SavedLocation(label: saved.label, onSaved: onSaved),
    );
  }
}

class _SavedLocation extends StatelessWidget {
  const _SavedLocation({required this.label, this.onSaved});

  final String label;
  final VoidCallback? onSaved;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.fromLTRB(13, 2, 6, 2),
      child: Row(
        children: [
          Icon(Icons.place_outlined, size: 20, color: palette.primary),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              PlanStrings.deliverTo(label),
              style: context.type.bodySmall.copyWith(color: palette.textStrong),
            ),
          ),
          TextButton(
            onPressed: () => showLocationSheet(context, onSaved: onSaved),
            style: TextButton.styleFrom(foregroundColor: palette.accent),
            child: const Text(PlanStrings.changeLocation),
          ),
        ],
      ),
    );
  }
}
