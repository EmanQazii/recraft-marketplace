import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../domain/search_query.dart';

/// Where Explore cards and tiles lead. Kept in one place so every list opens details the
/// same way.
extension ExploreNavigation on BuildContext {
  void openListing(int id) => push(AppRoutes.listing(id));
  void openProduct(int id) => push(AppRoutes.product(id));
  void openCraftsman(int id) => push(AppRoutes.craftsman(id));

  /// Results for [query], titled [title] (a category name, or "Search").
  void openResults(SearchQuery query, {required String title, bool openFilters = false}) => push(
    AppRoutes.search,
    extra: SearchArgs(query: query, title: title, openFilters: openFilters),
  );
}

/// What the results screen needs.
class SearchArgs {
  const SearchArgs({required this.query, required this.title, this.openFilters = false});

  final SearchQuery query;
  final String title;

  /// Open the filter sheet straight away (filter button on Explore home).
  final bool openFilters;
}
