import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../plan/domain/quote_request.dart';
import '../../seller/domain/seller_listing.dart';
import '../data/showcase_repository.dart';
import '../data/workshop_repository.dart';
import '../domain/job.dart';
import '../domain/open_job.dart';
import '../domain/quote_draft.dart';
import '../domain/showcase.dart';

final activeJobsCountProvider = FutureProvider.autoDispose<int?>(
  (ref) => ref.watch(workshopRepositoryProvider).activeJobs(),
);

/// Every request the craftsman was invited to, newest first; the tabs filter it.
final workshopRequestsProvider = FutureProvider.autoDispose<List<QuoteRequest>>(
  (ref) => ref.watch(workshopRepositoryProvider).requests(),
);

/// Public jobs near the workshop (the Job board tab).
final openJobsProvider = FutureProvider.autoDispose<List<OpenJob>>(
  (ref) => ref.watch(workshopRepositoryProvider).openJobs(),
);

final workshopRequestProvider = FutureProvider.autoDispose.family<QuoteRequest, int>(
  (ref, id) => ref.watch(workshopRepositoryProvider).request(id),
);

final quoteDraftProvider = FutureProvider.autoDispose.family<QuoteDraft, int>(
  (ref, id) => ref.watch(workshopRepositoryProvider).draft(id),
);

final workshopJobsProvider = FutureProvider.autoDispose.family<List<Job>, JobFilter>(
  (ref, filter) => ref.watch(workshopRepositoryProvider).jobs(filter: filter),
);

final workshopJobProvider = FutureProvider.autoDispose.family<Job, int>(
  (ref, id) => ref.watch(workshopRepositoryProvider).job(id),
);

extension WorkshopRefresh on WidgetRef {
  /// After a quote or a decline.
  void refreshRequests() => this
    ..invalidate(workshopRequestsProvider)
    ..invalidate(openJobsProvider)
    ..invalidate(workshopRequestProvider);

  /// After a job changes.
  void refreshJobs() => this
    ..invalidate(workshopJobsProvider)
    ..invalidate(workshopJobProvider)
    ..invalidate(activeJobsCountProvider);
}

// ---------- services, portfolio, products ----------

final servicesProvider = FutureProvider.autoDispose<List<ServiceOffer>>(
  (ref) => ref.watch(showcaseRepositoryProvider).services(),
);

final portfolioProvider = FutureProvider.autoDispose<List<PortfolioItem>>(
  (ref) => ref.watch(showcaseRepositoryProvider).portfolio(),
);

final myProductsProvider = FutureProvider.autoDispose.family<List<CraftsmanProduct>, ListingFilter>(
  (ref, filter) => ref.watch(showcaseRepositoryProvider).products(status: filter.status),
);

final myProductProvider = FutureProvider.autoDispose.family<CraftsmanProduct, int>(
  (ref, id) => ref.watch(showcaseRepositoryProvider).product(id),
);

extension ShowcaseRefresh on WidgetRef {
  void refreshProducts() => this
    ..invalidate(myProductsProvider)
    ..invalidate(myProductProvider);
}
