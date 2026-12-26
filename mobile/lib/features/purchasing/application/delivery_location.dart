import 'package:flutter/foundation.dart' show immutable;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/location/pakistan_cities.dart';
import '../../auth/application/session_controller.dart';
import '../data/delivery_location_repository.dart';
import '../purchasing_strings.dart';

/// Where the buyer wants items delivered: a pin and the words that describe it.
@immutable
class DeliveryLocation {
  const DeliveryLocation(this.pin, this.label);

  final GeoPin pin;

  /// "Your current location", a chosen city, or "Near Multan" for a pin saved earlier.
  final String label;
}

/// The buyer's delivery pin, loaded from the account. Setting it saves it to the account, so
/// delivery fees appear here and the next time, and distances in Explore use it too.
final deliveryLocationProvider =
    AsyncNotifierProvider<DeliveryLocationController, DeliveryLocation?>(
      DeliveryLocationController.new,
    );

class DeliveryLocationController extends AsyncNotifier<DeliveryLocation?> {
  @override
  Future<DeliveryLocation?> build() async {
    final userId = ref.watch(sessionProvider.select((s) => s.value?.id));
    if (userId == null) return null;
    final GeoPin? pin;
    try {
      pin = await ref.read(deliveryLocationRepositoryProvider).load();
    } on Object {
      return null; // unknown for now: the buyer can still set one at checkout
    }
    return pin == null
        ? null
        : DeliveryLocation(pin, PurchasingStrings.near(nearestCity(pin).name));
  }

  /// Saves [pin] to the account. The previous location stays if saving fails.
  Future<void> set(GeoPin pin, String label) async {
    final saved = await ref.read(deliveryLocationRepositoryProvider).save(pin);
    state = AsyncData(DeliveryLocation(saved ?? pin, label));
  }
}

/// The known city whose centre is closest to [pin]. Squared degrees are enough to compare
/// distances inside one country.
KnownCity nearestCity(GeoPin pin) {
  KnownCity? best;
  var bestScore = double.infinity;
  for (final c in allCities) {
    final dLat = c.centre.lat - pin.lat;
    final dLng = c.centre.lng - pin.lng;
    final score = dLat * dLat + dLng * dLng;
    if (score < bestScore) {
      bestScore = score;
      best = c;
    }
  }
  return best!;
}
