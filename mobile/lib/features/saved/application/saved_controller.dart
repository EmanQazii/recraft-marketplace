import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/saved_repository.dart';

String savedKey(String type, int id) => '$type:$id';

/// The signed-in user's saved items as `type:id` keys. Toggling updates the heart at once
/// and puts it back if the server refuses.
final savedProvider = NotifierProvider<SavedController, Set<String>>(SavedController.new);

class SavedController extends Notifier<Set<String>> {
  @override
  Set<String> build() {
    final userId = ref.watch(sessionProvider.select((s) => s.value?.id));
    if (userId != null) Future.microtask(_load);
    return const {};
  }

  Future<void> _load() async {
    try {
      final keys = await ref.read(savedRepositoryProvider).keys();
      if (ref.mounted) state = keys;
    } on Object {
      // Hearts stay empty; saving still works.
    }
  }

  bool isSaved(String type, int id) => state.contains(savedKey(type, id));

  /// Returns whether the item is saved afterwards. Throws if the server refused, after
  /// restoring the previous state.
  Future<bool> toggle(String type, int id) async {
    final key = savedKey(type, id);
    final wasSaved = state.contains(key);
    state = wasSaved ? ({...state}..remove(key)) : {...state, key};
    try {
      final repository = ref.read(savedRepositoryProvider);
      await (wasSaved ? repository.unsave(type, id) : repository.save(type, id));
      return !wasSaved;
    } on Object {
      if (ref.mounted) state = wasSaved ? {...state, key} : ({...state}..remove(key));
      rethrow;
    }
  }
}
