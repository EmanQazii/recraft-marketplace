import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../domain/app_notification.dart';

/// `/notifications`: the Activity feed and the Notifications screen.
class NotificationsRepository {
  NotificationsRepository(this._api);

  final ApiClient _api;

  static const pageSize = 30;

  /// Newest first; [chip] narrows to one Activity chip, [unread] leaves out read ones.
  Future<NotificationPage> list({NotificationChip? chip, bool unread = false, int offset = 0}) =>
      _api.get(
        '/notifications',
        query: {
          'chip': ?chip?.name,
          if (unread) 'unread': true,
          'limit': pageSize,
          'offset': offset,
        },
        decode: (json) {
          final map = json! as Map<String, dynamic>;
          return NotificationPage([
            for (final item in map['items'] as List)
              AppNotification.fromJson(item as Map<String, dynamic>),
          ], (map['total'] as num).toInt());
        },
      );

  Future<void> markRead(int id) => _api.post<void>('/notifications/$id/read', decode: (_) {});

  /// Every unread one, or only [chip]'s. Returns how many changed.
  Future<int> markAllRead({NotificationChip? chip}) => _api.post(
    chip == null ? '/notifications/read-all' : '/notifications/read-all?chip=${chip.name}',
    decode: (json) => ((json! as Map<String, dynamic>)['updated'] as num).toInt(),
  );
}

final notificationsRepositoryProvider = Provider<NotificationsRepository>(
  (ref) => NotificationsRepository(ref.watch(apiClientProvider)),
);
