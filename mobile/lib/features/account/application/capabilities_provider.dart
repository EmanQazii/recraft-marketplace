import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/account_repository.dart';
import '../domain/capabilities.dart';

/// The signed-in user's capabilities. Reloaded when the account changes; pull to refresh
/// calls `ref.invalidate(capabilitiesProvider)`.
final capabilitiesProvider = FutureProvider<Capabilities>((ref) async {
  // Rebuild for a different user (sign out and in again).
  ref.watch(sessionProvider.select((s) => s.value?.id));
  return ref.watch(accountRepositoryProvider).capabilities();
});
