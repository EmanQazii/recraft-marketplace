import 'package:flutter/foundation.dart' show immutable;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/network/api_exception.dart';
import '../data/orders_repository.dart';
import '../domain/cart_item.dart';
import '../domain/order.dart';
import 'cart_controller.dart';
import 'delivery_location.dart';

final myOrdersProvider = FutureProvider.autoDispose<List<Order>>(
  (ref) => ref.watch(ordersRepositoryProvider).myOrders(),
);

final orderProvider = FutureProvider.autoDispose.family<Order, int>(
  (ref, id) => ref.watch(ordersRepositoryProvider).order(id),
);

/// Delivery options for every selected item, keyed by item, loaded together. Reloaded when
/// the buyer sets a delivery location.
final deliveryOptionsProvider = FutureProvider.autoDispose<Map<String, List<DeliveryOption>>>((
  ref,
) async {
  final items = ref.watch(cartProvider);
  final repository = ref.watch(ordersRepositoryProvider);
  GeoPin? shipTo;
  try {
    shipTo = (await ref.watch(deliveryLocationProvider.future))?.pin;
  } on Object {
    shipTo = null; // no saved pin to use: the estimate says to add one
  }
  final options = await Future.wait(
    items.map((item) => repository.deliveryOptions(item, shipTo: shipTo)),
  );
  return {for (final (i, item) in items.indexed) item.key: options[i]};
});

/// What happened to one item when the request was sent.
@immutable
class PlacementResult {
  const PlacementResult({required this.item, this.order, this.error});

  final CartItem item;
  final Order? order;
  final ApiException? error;

  bool get ok => order != null;
}

/// Sends one order per selected item and removes the ones that went through from the
/// cart. Items that failed stay selected, so the buyer can fix them and try again.
final checkoutProvider = Provider<Checkout>(Checkout.new);

class Checkout {
  Checkout(this._ref);

  final Ref _ref;

  Future<List<PlacementResult>> submit({
    required DeliveryMethod method,
    String? address,
    String? note,
  }) async {
    final items = _ref.read(cartProvider);
    final repository = _ref.read(ordersRepositoryProvider);
    final location = method == DeliveryMethod.pickup
        ? null
        : _ref.read(deliveryLocationProvider).value?.pin;
    final results = <PlacementResult>[];
    for (final item in items) {
      try {
        final order = await repository.place(
          item,
          method: method,
          address: address,
          location: location,
          note: note,
        );
        results.add(PlacementResult(item: item, order: order));
      } on ApiException catch (error) {
        results.add(PlacementResult(item: item, error: error));
      }
    }
    _ref.read(cartProvider.notifier).removeAll([
      for (final r in results)
        if (r.ok) r.item.key,
    ]);
    _ref.invalidate(myOrdersProvider);
    return results;
  }
}
