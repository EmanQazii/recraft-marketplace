import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../../seller/domain/seller_listing.dart';
import '../domain/showcase.dart';

/// What the craftsman shows and sells: services (`/craftsmen/me/services`), the portfolio
/// (`/craftsmen/me/portfolio`) and finished products (`/products`, `/craftsmen/me/products`).
class ShowcaseRepository {
  ShowcaseRepository(this._api);

  final ApiClient _api;

  // ---------- services ----------

  Future<List<ServiceOffer>> services() => _api.get('/craftsmen/me/services', decode: _services);

  /// Replaces the whole list.
  Future<List<ServiceOffer>> setServices(List<ServiceOffer> services) => _api.put(
    '/craftsmen/me/services',
    body: {
      'services': [for (final s in services) s.toJson()],
    },
    decode: _services,
  );

  // ---------- portfolio ----------

  Future<List<PortfolioItem>> portfolio() => _api.get(
    '/craftsmen/me/portfolio',
    decode: (json) => [for (final i in json! as List) PortfolioItem.fromJson(i as Json)],
  );

  Future<PortfolioItem> addProject({required String title, String? description, int? categoryId}) =>
      _api.post(
        '/craftsmen/me/portfolio',
        body: {'title': title, 'description': description, 'category_id': categoryId},
        decode: _item,
      );

  Future<PortfolioItem> editProject(
    int id, {
    required String title,
    String? description,
    int? categoryId,
  }) => _api.put(
    '/craftsmen/me/portfolio/$id',
    body: {'title': title, 'description': description, 'category_id': categoryId},
    decode: _item,
  );

  Future<void> deleteProject(int id) => _api.delete('/craftsmen/me/portfolio/$id');

  Future<PortfolioItem> addProjectPhoto(int id, String path) async => _api.post(
    '/craftsmen/me/portfolio/$id/images',
    body: FormData.fromMap({'file': await MultipartFile.fromFile(path)}),
    decode: _item,
  );

  Future<PortfolioItem> removeProjectPhoto(int id, int imageId) => _api
      .delete('/craftsmen/me/portfolio/$id/images/$imageId')
      .then((_) async => (await portfolio()).firstWhere((i) => i.id == id));

  // ---------- products ----------

  Future<List<CraftsmanProduct>> products({ListingStatus? status, int limit = 100}) => _api.get(
    '/craftsmen/me/products',
    query: {'status': ?status?.api, 'limit': limit},
    decode: (json) => [
      for (final p in (json! as Json)['items'] as List) CraftsmanProduct.fromJson(p as Json),
    ],
  );

  Future<CraftsmanProduct> product(int id) =>
      _api.get('/craftsmen/me/products/$id', decode: _product);

  Future<CraftsmanProduct> createProduct(ProductInput input) =>
      _api.post('/products', body: input.toJson(), decode: _product);

  Future<CraftsmanProduct> updateProduct(int id, ProductInput input) =>
      _api.put('/products/$id', body: input.toJson(), decode: _product);

  Future<CraftsmanProduct> addProductPhoto(int id, String path) async => _api.post(
    '/products/$id/images',
    body: FormData.fromMap({'file': await MultipartFile.fromFile(path)}),
    decode: _product,
  );

  Future<CraftsmanProduct> removeProductPhoto(int id, int imageId) =>
      _api.delete('/products/$id/images/$imageId').then((_) => product(id));

  /// `submit`, `archive`, `mark_sold_out` or `relist`.
  Future<CraftsmanProduct> actOnProduct(int id, String action) => _api.post(
    '/products/$id/${action == 'mark_sold_out' ? 'sold-out' : action}',
    decode: _product,
  );

  Future<CraftsmanProduct> restock(int id, int quantity) =>
      _api.post('/products/$id/restock', body: {'quantity': quantity}, decode: _product);

  static List<ServiceOffer> _services(Object? json) => [
    for (final s in (json! as Json)['services'] as List) ServiceOffer.fromJson(s as Json),
  ];
  static PortfolioItem _item(Object? json) => PortfolioItem.fromJson(json! as Json);
  static CraftsmanProduct _product(Object? json) => CraftsmanProduct.fromJson(json! as Json);
}

final showcaseRepositoryProvider = Provider<ShowcaseRepository>(
  (ref) => ShowcaseRepository(ref.watch(apiClientProvider)),
);
