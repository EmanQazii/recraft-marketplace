import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/storage/preferences_provider.dart';
import '../domain/cart_item.dart';

/// Keeps each user's selected items on the device. The backend has no cart: an order is
/// placed per item when the request is sent.
class CartStore {
  CartStore(this._prefs);

  final SharedPreferences _prefs;

  String _key(int userId) => 'cart.$userId';

  List<CartItem> read(int userId) {
    final raw = _prefs.getString(_key(userId));
    if (raw == null) return const [];
    try {
      return [
        for (final item in jsonDecode(raw) as List) CartItem.fromJson(item as Map<String, dynamic>),
      ];
    } on FormatException {
      return const [];
    }
  }

  Future<void> write(int userId, List<CartItem> items) =>
      _prefs.setString(_key(userId), jsonEncode([for (final i in items) i.toJson()]));
}

final cartStoreProvider = Provider<CartStore>(
  (ref) => CartStore(ref.watch(sharedPreferencesProvider)),
);
