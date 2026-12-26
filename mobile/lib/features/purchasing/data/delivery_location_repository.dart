import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';

/// The buyer's saved pin, kept in `/me/preferences` as `location`. The backend uses it for
/// delivery fees and distances whenever a request does not name a pin of its own.
class DeliveryLocationRepository {
  DeliveryLocationRepository(this._api);

  final ApiClient _api;

  Future<GeoPin?> load() =>
      _api.get('/me/preferences', decode: (json) => GeoPin.fromJson((json! as Json)['location']));

  /// `PUT /me/preferences` replaces the whole record, so the other answers (styles, budget...)
  /// are read first and sent back unchanged with the new pin.
  Future<GeoPin?> save(GeoPin pin) async {
    final current = await _api.get('/me/preferences', decode: (json) => json! as Json);
    return _api.put(
      '/me/preferences',
      body: {...current, 'location': pin.toJson()},
      decode: (json) => GeoPin.fromJson((json! as Json)['location']),
    );
  }
}

final deliveryLocationRepositoryProvider = Provider<DeliveryLocationRepository>(
  (ref) => DeliveryLocationRepository(ref.watch(apiClientProvider)),
);
