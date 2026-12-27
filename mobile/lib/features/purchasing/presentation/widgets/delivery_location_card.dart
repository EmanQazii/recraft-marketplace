import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/location/device_location.dart';
import '../../../../core/location/geo_pin.dart';
import '../../../../core/location/pakistan_cities.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/search_picker_sheet.dart';
import '../../application/delivery_location.dart';
import '../../purchasing_strings.dart';

/// Where the items should go, set from the phone's position or a city. Without it seller
/// delivery and ReCraft transport cannot be priced, so it sits above the receiving options,
/// in a plan, and in Profile & Settings. [emptyTitle] and [emptyBody] say why it is needed
/// there. [onSaved] runs after a new location reached the account.
class DeliveryLocationCard extends ConsumerStatefulWidget {
  const DeliveryLocationCard({
    super.key,
    this.emptyTitle = PurchasingStrings.deliveryLocation,
    this.emptyBody = PurchasingStrings.noLocationBody,
    this.onSaved,
  });

  final String emptyTitle;
  final String emptyBody;
  final VoidCallback? onSaved;

  @override
  ConsumerState<DeliveryLocationCard> createState() => _DeliveryLocationCardState();
}

class _DeliveryLocationCardState extends ConsumerState<DeliveryLocationCard> {
  bool _locating = false;
  bool _fromCity = false;
  String? _failure;

  Future<void> _save(GeoPin pin, String label, {required bool fromCity}) async {
    final onSaved = widget.onSaved;
    try {
      await ref.read(deliveryLocationProvider.notifier).set(pin, label);
      if (mounted) setState(() => _fromCity = fromCity);
      onSaved?.call();
    } on Object {
      if (mounted) setState(() => _failure = PurchasingStrings.locationNotSaved);
    }
  }

  Future<void> _useDevice() async {
    setState(() {
      _locating = true;
      _failure = null;
    });
    try {
      final pin = await ref.read(deviceLocationProvider).current();
      await _save(pin, PurchasingStrings.currentLocation, fromCity: false);
    } on LocationFailure catch (e) {
      if (mounted) setState(() => _failure = e.message);
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  Future<void> _chooseCity() async {
    setState(() => _failure = null);
    final city = await showSearchPicker<KnownCity>(
      context,
      title: PurchasingStrings.chooseCity,
      searchHint: PurchasingStrings.searchCity,
      items: [for (final c in allCities) PickerItem(value: c, label: c.name, detail: c.province)],
      emptyMessage: PurchasingStrings.noCity,
    );
    if (city == null || !mounted) return;
    setState(() => _locating = true);
    await _save(city.centre, city.name, fromCity: true);
    if (mounted) setState(() => _locating = false);
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final location = ref.watch(deliveryLocationProvider).value;
    final message = _failure;
    return SurfaceCard(
      padding: const EdgeInsets.all(13),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                location == null ? Icons.add_location_alt_outlined : Icons.place_outlined,
                size: 20,
                color: location == null ? palette.accent : palette.primary,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      location?.label ?? widget.emptyTitle,
                      style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      location == null
                          ? widget.emptyBody
                          : _fromCity
                          ? PurchasingStrings.cityCentreNote
                          : PurchasingStrings.deliveryLocation,
                      style: type.micro.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          // One above the other: side by side, a phone cuts the labels off.
          AppButton.secondary(
            label: _locating ? PurchasingStrings.locating : PurchasingStrings.useMyLocation,
            icon: Icons.my_location,
            loading: _locating,
            onPressed: _useDevice,
          ),
          const SizedBox(height: AppSpacing.xs),
          AppButton.secondary(
            label: PurchasingStrings.chooseCity,
            icon: Icons.location_city_outlined,
            onPressed: _locating ? null : _chooseCity,
          ),
          Reveal(
            visible: message != null,
            child: Padding(
              padding: const EdgeInsets.only(top: AppSpacing.xs),
              child: Text(message ?? '', style: type.note.copyWith(color: palette.danger)),
            ),
          ),
        ],
      ),
    );
  }
}
