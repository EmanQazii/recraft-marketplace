import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../domain/common.dart';
import '../domain/craftsman.dart';
import '../domain/material.dart';
import '../domain/product.dart';
import '../domain/search_query.dart';

/// The public marketplace: categories, search and detail pages. Everything here works
/// signed in or out; signed in, distances use the buyer's saved pin.
class ExploreRepository {
  ExploreRepository(this._api);

  final ApiClient _api;

  static const pageSize = 20;

  Future<List<MaterialCategory>> materialCategories() => _api.get(
    '/material-types',
    decode: (json) => [for (final c in json! as List) MaterialCategory.fromJson(c as Json)],
  );

  Future<List<Category>> productCategories() => _categories('/products/categories');

  /// Craftsman skills are the project categories.
  Future<List<Category>> skills() => _categories('/template-categories');

  Future<ResultPage<Listing>> searchListings(SearchQuery query, {int offset = 0, int? limit}) =>
      _search('/listings', query, offset, limit, Listing.fromJson);

  Future<ResultPage<Product>> searchProducts(SearchQuery query, {int offset = 0, int? limit}) =>
      _search('/products', query, offset, limit, Product.fromJson);

  Future<ResultPage<Craftsman>> searchCraftsmen(SearchQuery query, {int offset = 0, int? limit}) =>
      _search('/craftsmen', query, offset, limit, Craftsman.fromJson);

  Future<Listing> listing(int id) =>
      _api.get('/listings/$id', decode: (json) => Listing.fromJson(json! as Json));

  Future<Product> product(int id) =>
      _api.get('/products/$id', decode: (json) => Product.fromJson(json! as Json));

  Future<Craftsman> craftsman(int id) =>
      _api.get('/craftsmen/$id', decode: (json) => Craftsman.fromJson(json! as Json));

  Future<List<Category>> _categories(String path) => _api.get(
    path,
    decode: (json) => [for (final c in json! as List) Category.fromJson(c as Json)],
  );

  Future<ResultPage<T>> _search<T>(
    String path,
    SearchQuery query,
    int offset,
    int? limit,
    T Function(Json) item,
  ) {
    return _api.get(
      path,
      query: {...query.toParams(), 'limit': limit ?? pageSize, 'offset': offset},
      decode: (json) => ResultPage.fromJson(json! as Json, item),
    );
  }
}

final exploreRepositoryProvider = Provider<ExploreRepository>(
  (ref) => ExploreRepository(ref.watch(apiClientProvider)),
);
