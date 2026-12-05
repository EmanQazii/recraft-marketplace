import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../../purchasing/domain/order.dart';
import '../domain/seller_listing.dart';
import '../domain/seller_order.dart';
import '../domain/seller_profile.dart';

/// The seller's side of the API: their profile and stats, `/sellers/me/listings`, the
/// `/listings` write endpoints, and orders with `role=selling`.
class SellerRepository {
  SellerRepository(this._api);

  final ApiClient _api;

  Future<SellerProfile> profile() =>
      _api.get('/sellers/me', decode: (json) => SellerProfile.fromJson(json! as Json));

  /// Null when the user has no approved or suspended seller profile.
  Future<SellerStats?> stats() => _api.get(
    '/me/stats',
    decode: (json) {
      final seller = (json! as Json)['seller'];
      return seller == null ? null : SellerStats.fromJson(seller as Json);
    },
  );

  Future<List<SellerListing>> listings({ListingStatus? status, int limit = 100}) => _api.get(
    '/sellers/me/listings',
    query: {'status': ?status?.api, 'limit': limit},
    decode: (json) => [
      for (final l in (json! as Json)['items'] as List) SellerListing.fromJson(l as Json),
    ],
  );

  Future<SellerListing> listing(int id) => _api.get('/sellers/me/listings/$id', decode: _listing);

  Future<SellerListing> create(ListingInput input) =>
      _api.post('/listings', body: input.toJson(), decode: _listing);

  Future<SellerListing> update(int id, ListingInput input) =>
      _api.put('/listings/$id', body: input.toJson(), decode: _listing);

  Future<SellerListing> addPhoto(int id, String path) async => _api.post(
    '/listings/$id/images',
    body: FormData.fromMap({'file': await MultipartFile.fromFile(path)}),
    decode: _listing,
  );

  Future<SellerListing> removePhoto(int id, int imageId) =>
      _api.delete('/listings/$id/images/$imageId').then((_) => listing(id));

  /// `submit`, `archive`, `mark_sold_out` or `relist`.
  Future<SellerListing> act(int id, String action) => _api.post(
    '/listings/$id/${action == 'mark_sold_out' ? 'sold-out' : action}',
    decode: _listing,
  );

  Future<List<Order>> requests({RequestFilter filter = RequestFilter.all, int limit = 50}) =>
      _api.get(
        '/orders',
        query: {'role': 'selling', 'status': filter.statuses, 'limit': limit},
        decode: (json) => [
          for (final o in (json! as Json)['items'] as List) Order.fromJson(o as Json),
        ],
      );

  /// `confirm`, `reject`, `ready`, `out-for-delivery`, `complete` or `cancel`.
  Future<Order> actOnRequest(int id, String action, {String? reason}) => _api.post(
    '/orders/$id/$action',
    body: {'reason': ?reason},
    decode: (json) => Order.fromJson(json! as Json),
  );

  Future<Order> reviseFee(int id, {required int fee, String? reason}) => _api.post(
    '/orders/$id/revise-fee',
    body: {'fee': fee, 'reason': ?reason},
    decode: (json) => Order.fromJson(json! as Json),
  );

  static SellerListing _listing(Object? json) => SellerListing.fromJson(json! as Json);
}

final sellerRepositoryProvider = Provider<SellerRepository>(
  (ref) => SellerRepository(ref.watch(apiClientProvider)),
);
