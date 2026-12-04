import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/badge_repository.dart';

/// Unread counts, refreshed every [interval] while the shell is open. Failures keep the
/// last known counts: a missing badge is better than an error on the navigation bar.
final badgesProvider = NotifierProvider<BadgesController, BadgeCounts>(BadgesController.new);

class BadgesController extends Notifier<BadgeCounts> {
  static const interval = Duration(seconds: 60);

  Timer? _timer;

  @override
  BadgeCounts build() {
    ref.watch(sessionProvider.select((s) => s.value?.id));
    _timer = Timer.periodic(interval, (_) => refresh());
    ref.onDispose(() => _timer?.cancel());
    Future.microtask(refresh);
    return const BadgeCounts();
  }

  Future<void> refresh() async {
    try {
      final counts = await ref.read(badgeRepositoryProvider).fetch();
      if (ref.mounted) state = counts;
    } on Object {
      // Keep the previous counts.
    }
  }
}
