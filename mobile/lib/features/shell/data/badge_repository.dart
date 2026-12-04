import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';

/// Unread counts for the navigation and header badges.
class BadgeCounts {
  const BadgeCounts({this.chat = 0, this.notifications = 0});

  /// Unread chat messages (`GET /conversations/unread-count`).
  final int chat;

  /// Unread notifications (`GET /notifications/unread-counts`).
  final int notifications;
}

class BadgeRepository {
  BadgeRepository(this._api);

  final ApiClient _api;

  Future<BadgeCounts> fetch() async {
    int total(Object? json) => ((json! as Map<String, dynamic>)['total'] as num).toInt();
    final results = await Future.wait([
      _api.get('/conversations/unread-count', decode: total),
      _api.get('/notifications/unread-counts', decode: total),
    ]);
    return BadgeCounts(chat: results[0], notifications: results[1]);
  }
}

final badgeRepositoryProvider = Provider<BadgeRepository>(
  (ref) => BadgeRepository(ref.watch(apiClientProvider)),
);
