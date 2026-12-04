import 'package:flutter/foundation.dart' show immutable, setEquals;

import 'common.dart';

/// The three things Explore searches.
enum ExploreKind {
  materials('Materials', 'listing'),
  products('Products', 'product'),
  craftsmen('Craftsmen', 'craftsman');

  const ExploreKind(this.label, this.savedType);

  final String label;

  /// Item type for `/saved/{type}/{id}`.
  final String savedType;

  List<SortOption> get sorts => switch (this) {
    materials => const [
      SortOption.bestMatch,
      SortOption.newest,
      SortOption.priceAsc,
      SortOption.priceDesc,
      SortOption.nearest,
    ],
    products => SortOption.values,
    craftsmen => const [SortOption.bestMatch, SortOption.nearest, SortOption.rating],
  };
}

enum SortOption {
  bestMatch('best_match', 'Best match'),
  newest('newest', 'Newest first'),
  priceAsc('price_asc', 'Price: low to high'),
  priceDesc('price_desc', 'Price: high to low'),
  nearest('nearest', 'Nearest first'),
  rating('rating', 'Top rated');

  const SortOption(this.api, this.label);

  final String api;
  final String label;
}

/// A price band offered in the filters.
enum PriceBand {
  any('Any price', null, null),
  under500('Under PKR 500', null, 499),
  mid('PKR 500–2,000', 500, 2000),
  over2000('PKR 2,000+', 2000, null);

  const PriceBand(this.label, this.min, this.max);

  final String label;
  final int? min;
  final int? max;
}

/// Everything that decides a list of results: kind, text, category, filters and sort.
/// Immutable and comparable, so it can key a provider: the same query shares one cache.
@immutable
class SearchQuery {
  const SearchQuery({
    required this.kind,
    this.text,
    this.category,
    this.typeId,
    this.price = PriceBand.any,
    this.grades = const {},
    this.deliveryOnly = false,
    this.includeSoldOut = false,
    this.reclaimedOnly = false,
    this.minRating,
    this.availableOnly = false,
    this.sort = SortOption.bestMatch,
  });

  final ExploreKind kind;
  final String? text;

  /// Material category slug, product category slug or craftsman skill slug.
  final String? category;

  /// Material type (sub-category chip); materials only.
  final int? typeId;
  final PriceBand price;
  final Set<Grade> grades;
  final bool deliveryOnly;
  final bool includeSoldOut;
  final bool reclaimedOnly;
  final double? minRating;
  final bool availableOnly;
  final SortOption sort;

  /// How many filters from the filter sheet are on (for the badge on the filter button).
  int get activeFilters => [
    price != PriceBand.any,
    grades.isNotEmpty,
    deliveryOnly,
    includeSoldOut,
    reclaimedOnly,
    minRating != null,
    availableOnly,
  ].where((on) => on).length;

  /// The same search with the filter-sheet choices reset.
  SearchQuery withoutFilters() =>
      SearchQuery(kind: kind, text: text, category: category, typeId: typeId, sort: sort);

  SearchQuery copyWith({
    String? Function()? text,
    String? Function()? category,
    int? Function()? typeId,
    PriceBand? price,
    Set<Grade>? grades,
    bool? deliveryOnly,
    bool? includeSoldOut,
    bool? reclaimedOnly,
    double? Function()? minRating,
    bool? availableOnly,
    SortOption? sort,
  }) {
    return SearchQuery(
      kind: kind,
      text: text == null ? this.text : text(),
      category: category == null ? this.category : category(),
      typeId: typeId == null ? this.typeId : typeId(),
      price: price ?? this.price,
      grades: grades ?? this.grades,
      deliveryOnly: deliveryOnly ?? this.deliveryOnly,
      includeSoldOut: includeSoldOut ?? this.includeSoldOut,
      reclaimedOnly: reclaimedOnly ?? this.reclaimedOnly,
      minRating: minRating == null ? this.minRating : minRating(),
      availableOnly: availableOnly ?? this.availableOnly,
      sort: sort ?? this.sort,
    );
  }

  /// Query parameters for the kind's search endpoint.
  Map<String, Object> toParams() {
    final words = text?.trim();
    return {
      if (words != null && words.isNotEmpty) 'q': words,
      'sort': sort.api,
      ...switch (kind) {
        ExploreKind.materials => {
          'category': ?category,
          'material_type_id': ?typeId,
          'min_price': ?price.min,
          'max_price': ?price.max,
          if (grades.isNotEmpty) 'grade': [for (final g in grades) g.code],
          if (deliveryOnly) 'delivery_available': 'true',
          if (includeSoldOut) 'in_stock': 'false',
        },
        ExploreKind.products => {
          'category': ?category,
          'min_price': ?price.min,
          'max_price': ?price.max,
          if (deliveryOnly) 'delivery_available': 'true',
          if (includeSoldOut) 'in_stock': 'false',
          if (reclaimedOnly) 'reclaimed': 'true',
        },
        ExploreKind.craftsmen => {
          'skill': ?category,
          'min_rating': ?minRating,
          if (availableOnly) 'available': 'true',
        },
      },
    };
  }

  @override
  bool operator ==(Object other) =>
      other is SearchQuery &&
      other.kind == kind &&
      other.text == text &&
      other.category == category &&
      other.typeId == typeId &&
      other.price == price &&
      setEquals(other.grades, grades) &&
      other.deliveryOnly == deliveryOnly &&
      other.includeSoldOut == includeSoldOut &&
      other.reclaimedOnly == reclaimedOnly &&
      other.minRating == minRating &&
      other.availableOnly == availableOnly &&
      other.sort == sort;

  @override
  int get hashCode => Object.hash(
    kind,
    text,
    category,
    typeId,
    price,
    Object.hashAllUnordered(grades),
    deliveryOnly,
    includeSoldOut,
    reclaimedOnly,
    minRating,
    availableOnly,
    sort,
  );
}
