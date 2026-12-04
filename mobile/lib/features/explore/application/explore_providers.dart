import 'package:flutter/foundation.dart' show immutable;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/explore_repository.dart';
import '../domain/common.dart';
import '../domain/craftsman.dart';
import '../domain/material.dart';
import '../domain/product.dart';
import '../domain/search_query.dart';

final materialCategoriesProvider = FutureProvider<List<MaterialCategory>>(
  (ref) => ref.watch(exploreRepositoryProvider).materialCategories(),
);

final productCategoriesProvider = FutureProvider<List<Category>>(
  (ref) => ref.watch(exploreRepositoryProvider).productCategories(),
);

final skillsProvider = FutureProvider<List<Category>>(
  (ref) => ref.watch(exploreRepositoryProvider).skills(),
);

final listingProvider = FutureProvider.autoDispose.family<Listing, int>(
  (ref, id) => ref.watch(exploreRepositoryProvider).listing(id),
);

final productProvider = FutureProvider.autoDispose.family<Product, int>(
  (ref, id) => ref.watch(exploreRepositoryProvider).product(id),
);

final craftsmanProvider = FutureProvider.autoDispose.family<Craftsman, int>(
  (ref, id) => ref.watch(exploreRepositoryProvider).craftsman(id),
);

/// Results loaded so far for one query.
@immutable
class Paged<T> {
  const Paged({required this.items, required this.total, this.loadingMore = false, this.note});

  final List<T> items;
  final int total;
  final bool loadingMore;

  /// The backend's distance note, when distances are shown.
  final String? note;

  bool get hasMore => items.length < total;

  Paged<T> copyWith({List<T>? items, bool? loadingMore}) => Paged(
    items: items ?? this.items,
    total: total,
    loadingMore: loadingMore ?? this.loadingMore,
    note: note,
  );
}

/// Loads the first page of [query] and more on demand ([loadMore], called near the end of
/// the list). Pull to refresh invalidates the provider.
abstract class PagedController<T> extends AsyncNotifier<Paged<T>> {
  PagedController(this.query);

  final SearchQuery query;

  Future<ResultPage<T>> fetch(ExploreRepository repository, int offset);

  @override
  Future<Paged<T>> build() async {
    final page = await fetch(ref.watch(exploreRepositoryProvider), 0);
    return Paged(items: page.items, total: page.total, note: page.distanceNote);
  }

  Future<void> loadMore() async {
    final current = state.value;
    if (current == null || current.loadingMore || !current.hasMore) return;
    state = AsyncData(current.copyWith(loadingMore: true));
    try {
      final page = await fetch(ref.read(exploreRepositoryProvider), current.items.length);
      if (!ref.mounted) return;
      state = AsyncData(
        current.copyWith(items: [...current.items, ...page.items], loadingMore: false),
      );
    } on Object {
      // Keep what is shown; scrolling again retries.
      if (ref.mounted) state = AsyncData(current.copyWith(loadingMore: false));
    }
  }
}

class ListingResults extends PagedController<Listing> {
  ListingResults(super.query);

  @override
  Future<ResultPage<Listing>> fetch(ExploreRepository repository, int offset) =>
      repository.searchListings(query, offset: offset);
}

class ProductResults extends PagedController<Product> {
  ProductResults(super.query);

  @override
  Future<ResultPage<Product>> fetch(ExploreRepository repository, int offset) =>
      repository.searchProducts(query, offset: offset);
}

class CraftsmanResults extends PagedController<Craftsman> {
  CraftsmanResults(super.query);

  @override
  Future<ResultPage<Craftsman>> fetch(ExploreRepository repository, int offset) =>
      repository.searchCraftsmen(query, offset: offset);
}

final listingResultsProvider = AsyncNotifierProvider.autoDispose
    .family<ListingResults, Paged<Listing>, SearchQuery>(ListingResults.new);

final productResultsProvider = AsyncNotifierProvider.autoDispose
    .family<ProductResults, Paged<Product>, SearchQuery>(ProductResults.new);

final craftsmanResultsProvider = AsyncNotifierProvider.autoDispose
    .family<CraftsmanResults, Paged<Craftsman>, SearchQuery>(CraftsmanResults.new);
