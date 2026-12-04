import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';

/// `/saved`: the hearts on materials, products and craftsmen.
class SavedRepository {
  SavedRepository(this._api);

  final ApiClient _api;

  /// Every saved item as `type:id` keys, e.g. `listing:12`.
  Future<Set<String>> keys() => _api.get(
    '/saved/ids',
    decode: (json) => {
      for (final entry in (json! as Map<String, dynamic>).entries)
        for (final id in entry.value as List) '${entry.key}:$id',
    },
  );

  Future<void> save(String type, int id) => _api.post<void>('/saved/$type/$id', decode: (_) {});

  Future<void> unsave(String type, int id) => _api.delete('/saved/$type/$id');
}

final savedRepositoryProvider = Provider<SavedRepository>(
  (ref) => SavedRepository(ref.watch(apiClientProvider)),
);
