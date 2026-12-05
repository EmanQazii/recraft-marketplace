import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../explore/application/explore_providers.dart' show Paged;
import '../data/saved_repository.dart';
import '../domain/saved_item.dart';
import 'saved_controller.dart';

/// The Saved Items list for one tab (null: all), newest first, more pages on demand.
class SavedItemsController extends AsyncNotifier<Paged<SavedItem>> {
  SavedItemsController(this.type);

  final SavedType? type;

  @override
  Future<Paged<SavedItem>> build() async {
    final page = await ref.watch(savedRepositoryProvider).list(type: type);
    return Paged(items: page.items, total: page.total);
  }

  Future<void> loadMore() async {
    final current = state.value;
    if (current == null || current.loadingMore || !current.hasMore) return;
    state = AsyncData(current.copyWith(loadingMore: true));
    try {
      final page = await ref
          .read(savedRepositoryProvider)
          .list(type: type, offset: current.items.length);
      if (!ref.mounted) return;
      state = AsyncData(
        current.copyWith(items: [...current.items, ...page.items], loadingMore: false),
      );
    } on Object {
      if (ref.mounted) state = AsyncData(current.copyWith(loadingMore: false));
    }
  }

  /// Unsaves [item] (the hearts elsewhere empty too) and drops it from the list. Throws if
  /// the server refuses, leaving the list as it was.
  Future<void> remove(SavedItem item) async {
    final saved = ref.read(savedProvider.notifier);
    if (saved.isSaved(item.type.name, item.id)) {
      await saved.toggle(item.type.name, item.id);
    } else {
      await ref.read(savedRepositoryProvider).unsave(item.type.name, item.id);
    }
    final current = state.value;
    if (current == null || !ref.mounted) return;
    state = AsyncData(
      Paged(
        items: current.items.where((i) => i.key != item.key).toList(),
        total: current.total - 1,
      ),
    );
  }
}

final savedItemsProvider = AsyncNotifierProvider.autoDispose
    .family<SavedItemsController, Paged<SavedItem>, SavedType?>(SavedItemsController.new);
