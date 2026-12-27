import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../explore/domain/common.dart';
import '../../explore/domain/craftsman.dart';
import '../../purchasing/application/delivery_location.dart';
import '../data/plan_repository.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';
import '../domain/quote_request.dart';

/// "My Projects": the buyer's saved plans, newest first.
final myPlansProvider = FutureProvider.autoDispose<List<SavedPlanCard>>(
  (ref) => ref.watch(planRepositoryProvider).myPlans(),
);

/// "Project Ideas for You": ranked by what can be built from listings nearby.
final projectIdeasProvider = FutureProvider.autoDispose<List<ProjectCard>>(
  (ref) => ref.watch(planRepositoryProvider).forMe(),
);

/// "Quick to Make": the shortest projects first.
final quickProjectsProvider = FutureProvider.autoDispose<List<ProjectCard>>((ref) async {
  final page = await ref.watch(planRepositoryProvider).projects(sort: 'quickest', limit: 10);
  return page.items;
});

/// A search of every published project.
typedef ProjectSearch = ({String query, String? category});

final projectSearchProvider = FutureProvider.autoDispose
    .family<ResultPage<ProjectCard>, ProjectSearch>(
      (ref, search) => ref
          .watch(planRepositoryProvider)
          .projects(query: search.query, category: search.category, limit: 50),
    );

final projectProvider = FutureProvider.autoDispose.family<ProjectDetail, String>(
  (ref, slug) => ref.watch(planRepositoryProvider).project(slug),
);

/// The live plan for a project at some sizes. Nothing is saved. The backend prices delivery
/// to the buyer's saved location, so a new location plans it again.
final planPreviewProvider = FutureProvider.autoDispose.family<PlanResult, PlanSpec>((
  ref,
  spec,
) async {
  final repository = ref.watch(planRepositoryProvider);
  await ref.watch(deliveryLocationProvider.future);
  return repository.preview(spec);
});

typedef CraftsmanSearch = ({String slug, String query});

final craftsmenForProvider = FutureProvider.autoDispose.family<List<Craftsman>, CraftsmanSearch>(
  (ref, search) => ref.watch(planRepositoryProvider).craftsmenFor(search.slug, query: search.query),
);

final quoteRequestProvider = FutureProvider.autoDispose.family<QuoteRequest, int>(
  (ref, id) => ref.watch(planRepositoryProvider).request(id),
);
