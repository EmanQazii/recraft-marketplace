import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../account/application/capabilities_provider.dart';
import '../../account/domain/capabilities.dart';
import '../data/application_repository.dart';
import '../domain/provider_profile.dart';

/// Fresh capabilities, every profile the user has started, and (for a craftsman) whether the
/// portfolio already has a photo. Feeds the application form and "Application Status".
final applicationSeedProvider = FutureProvider.autoDispose<ApplicationSeed>((ref) async {
  final repository = ref.watch(applicationRepositoryProvider);
  final capabilities = await ref.watch(capabilitiesProvider.future);
  final started = [
    for (final kind in ProfileKind.values)
      if (capabilities.of(kind).status != ProfileStatus.none) kind,
  ];
  final loaded = await Future.wait(started.map(repository.profile));
  final profiles = {for (final p in loaded.nonNulls) p.kind: p};
  final hasWorkPhotos =
      profiles.containsKey(ProfileKind.craftsman) && await repository.hasWorkPhotos();
  return ApplicationSeed(
    capabilities: capabilities,
    profiles: profiles,
    hasWorkPhotos: hasWorkPhotos,
  );
});

/// One of the user's own profiles, or null if it was never started.
final providerProfileProvider = FutureProvider.autoDispose.family<ProviderProfile?, ProfileKind>(
  (ref, kind) => ref.watch(applicationRepositoryProvider).profile(kind),
);

extension ApplicationRefresh on WidgetRef {
  /// After submitting: Studio and the status screen show the new state.
  void refreshApplications() {
    invalidate(capabilitiesProvider);
    invalidate(applicationSeedProvider);
  }
}
