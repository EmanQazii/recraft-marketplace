import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../domain/search_query.dart';

/// Which Explore tab (Materials, Products, Craftsmen) is open; kept while the app runs.
final exploreKindProvider = NotifierProvider<ExploreKindController, ExploreKind>(
  ExploreKindController.new,
);

class ExploreKindController extends Notifier<ExploreKind> {
  @override
  ExploreKind build() => ExploreKind.materials;

  void select(ExploreKind kind) => state = kind;
}
