import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/cart_store.dart';
import '../domain/cart_item.dart';

/// The signed-in user's selected items, saved on every change.
final cartProvider = NotifierProvider<CartController, List<CartItem>>(CartController.new);

class CartController extends Notifier<List<CartItem>> {
  int? get _userId => ref.read(sessionProvider).value?.id;

  @override
  List<CartItem> build() {
    final userId = ref.watch(sessionProvider.select((s) => s.value?.id));
    return userId == null ? const [] : ref.read(cartStoreProvider).read(userId);
  }

  bool contains(CartItem item) => state.any((i) => i.key == item.key);

  /// Adds [item], or raises its quantity if it is already selected.
  void add(CartItem item) {
    final existing = state.where((i) => i.key == item.key).firstOrNull;
    if (existing == null) {
      _save([...state, item]);
    } else {
      setQuantity(existing, existing.quantity + item.quantity);
    }
  }

  void setQuantity(CartItem item, int quantity) {
    final clamped = quantity.clamp(1, item.maxQuantity);
    _save([for (final i in state) i.key == item.key ? i.copyWith(quantity: clamped) : i]);
  }

  void updatePrice(CartItem item, int price) =>
      _save([for (final i in state) i.key == item.key ? i.copyWith(unitPrice: price) : i]);

  void remove(CartItem item) => _save([
    for (final i in state)
      if (i.key != item.key) i,
  ]);

  void removeAll(Iterable<String> keys) {
    final drop = keys.toSet();
    _save([
      for (final i in state)
        if (!drop.contains(i.key)) i,
    ]);
  }

  void _save(List<CartItem> items) {
    state = items;
    final userId = _userId;
    if (userId != null) ref.read(cartStoreProvider).write(userId, items);
  }
}
