import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../domain/saved_item.dart';

/// `/saved`: the hearts on materials, products, project ideas and craftsmen, and the
/// Saved Items list.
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

  static const pageSize = 50;

  /// Newest first; [type] narrows to one kind.
  Future<({List<SavedItem> items, int total})> list({SavedType? type, int offset = 0}) => _api.get(
    '/saved',
    query: {'type': ?type?.name, 'limit': pageSize, 'offset': offset},
    decode: (json) {
      final map = json! as Map<String, dynamic>;
      return (
        items: [
          for (final item in map['items'] as List) SavedItem.fromJson(item as Map<String, dynamic>),
        ],
        total: (map['total'] as num).toInt(),
      );
    },
  );

  Future<void> save(String type, int id) => _api.post<void>('/saved/$type/$id', decode: (_) {});

  Future<void> unsave(String type, int id) => _api.delete('/saved/$type/$id');
}

final savedRepositoryProvider = Provider<SavedRepository>(
  (ref) => SavedRepository(ref.watch(apiClientProvider)),
);
