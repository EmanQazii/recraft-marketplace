import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../domain/cart_item.dart';
import '../domain/order.dart';

/// `/orders` and `/delivery/estimate` from the buyer's side.
class OrdersRepository {
  OrdersRepository(this._api);

  final ApiClient _api;

  /// Delivery options for one item, each with its fee or the reason it is not offered.
  /// Without [shipTo] the backend uses the account's saved pin, if any.
  Future<List<DeliveryOption>> deliveryOptions(CartItem item, {GeoPin? shipTo}) => _api.get(
    '/delivery/estimate',
    query: {
      item.kind == CartKind.listing ? 'listing_id' : 'product_id': item.id,
      'quantity': item.quantity,
      'lat': ?shipTo?.lat,
      'lng': ?shipTo?.lng,
    },
    decode: (json) => [
      for (final o in (json! as Json)['options'] as List) DeliveryOption.fromJson(o as Json),
    ],
  );

  /// Places one order for [item]. The price shown is sent so a change is reported
  /// (409 PRICE_CHANGED) rather than silently charged.
  Future<Order> place(
    CartItem item, {
    required DeliveryMethod method,
    String? address,
    GeoPin? location,
    String? note,
  }) {
    return _api.post(
      '/orders',
      body: {
        item.kind == CartKind.listing ? 'listing_id' : 'product_id': item.id,
        'quantity': item.quantity,
        'expected_unit_price': item.unitPrice,
        'delivery_method': method.api,
        'ship_to': {'address': ?address, 'location': ?location?.toJson()},
        'buyer_note': ?note,
      },
      decode: (json) => Order.fromJson(((json! as Json)['orders'] as List).first as Json),
    );
  }

  Future<List<Order>> myOrders() => _api.get(
    '/orders',
    query: {'role': 'buying', 'limit': 50},
    decode: (json) => [for (final o in (json! as Json)['items'] as List) Order.fromJson(o as Json)],
  );

  Future<Order> order(int id) =>
      _api.get('/orders/$id', decode: (json) => Order.fromJson(json! as Json));

  /// `cancel`, `accept-fee` or `decline-fee`.
  Future<Order> act(int id, String action, {String? reason}) => _api.post(
    '/orders/$id/$action',
    body: {'reason': ?reason},
    decode: (json) => Order.fromJson(json! as Json),
  );
}

final ordersRepositoryProvider = Provider<OrdersRepository>(
  (ref) => OrdersRepository(ref.watch(apiClientProvider)),
);
