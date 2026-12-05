import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../explore/application/explore_providers.dart' show Paged;
import '../../shell/application/badges_provider.dart';
import '../data/notifications_repository.dart';
import '../domain/app_notification.dart';

/// Which notifications a feed shows: one chip or all, and optionally only unread ones.
typedef NotificationQuery = ({NotificationChip? chip, bool unreadOnly});

/// A notification feed, newest first, with more pages loaded on demand. Reading updates
/// the row at once and the header badge after the server agrees.
class NotificationFeed extends AsyncNotifier<Paged<AppNotification>> {
  NotificationFeed(this.query);

  final NotificationQuery query;

  NotificationsRepository get _repository => ref.read(notificationsRepositoryProvider);

  @override
  Future<Paged<AppNotification>> build() async {
    final page = await ref
        .watch(notificationsRepositoryProvider)
        .list(chip: query.chip, unread: query.unreadOnly);
    return Paged(items: page.items, total: page.total);
  }

  Future<void> loadMore() async {
    final current = state.value;
    if (current == null || current.loadingMore || !current.hasMore) return;
    state = AsyncData(current.copyWith(loadingMore: true));
    try {
      final page = await _repository.list(
        chip: query.chip,
        unread: query.unreadOnly,
        offset: current.items.length,
      );
      if (!ref.mounted) return;
      state = AsyncData(
        current.copyWith(items: [...current.items, ...page.items], loadingMore: false),
      );
    } on Object {
      if (ref.mounted) state = AsyncData(current.copyWith(loadingMore: false));
    }
  }

  /// Marks one read. Failures are ignored: it stays unread on the server and the dot comes
  /// back on the next refresh.
  Future<void> markRead(AppNotification notification) async {
    if (!notification.unread) return;
    _replace((n) => n.id == notification.id ? n.markedRead(DateTime.now()) : n);
    try {
      await _repository.markRead(notification.id);
      await ref.read(badgesProvider.notifier).refresh();
    } on Object {
      // See above.
    }
  }

  /// Marks every unread one in this feed's chip read. Restores the dots and rethrows if
  /// the server refuses.
  Future<void> markAllRead() async {
    final before = state.value;
    if (before == null) return;
    final now = DateTime.now();
    _replace((n) => n.markedRead(now));
    try {
      await _repository.markAllRead(chip: query.chip);
      await ref.read(badgesProvider.notifier).refresh();
    } on Object {
      if (ref.mounted) state = AsyncData(before);
      rethrow;
    }
  }

  void _replace(AppNotification Function(AppNotification) change) {
    final current = state.value;
    if (current == null) return;
    state = AsyncData(current.copyWith(items: current.items.map(change).toList()));
  }
}

final notificationFeedProvider = AsyncNotifierProvider.autoDispose
    .family<NotificationFeed, Paged<AppNotification>, NotificationQuery>(NotificationFeed.new);
