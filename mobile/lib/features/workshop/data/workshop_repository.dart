import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../../plan/domain/quote_request.dart';
import '../domain/job.dart';
import '../domain/open_job.dart';
import '../domain/quote_draft.dart';

/// The craftsman's side of the API: requests they were invited to (`role=crafting`), quote
/// drafts and quotes, declines, and their commission jobs.
class WorkshopRepository {
  WorkshopRepository(this._api);

  final ApiClient _api;

  /// Jobs the craftsman has open, from `GET /me/stats`; null without a craftsman profile.
  Future<int?> activeJobs() => _api.get(
    '/me/stats',
    decode: (json) => ((json! as Json)['craftsman'] as Json?)?['jobs_active'] as int?,
  );

  Future<List<QuoteRequest>> requests({int limit = 100}) => _api.get(
    '/requests',
    query: {'role': 'crafting', 'limit': limit},
    decode: (json) => [
      for (final r in (json! as Json)['items'] as List) QuoteRequest.fromJson(r as Json),
    ],
  );

  /// The job board: public jobs near the workshop that still take quotes, nearest first.
  Future<List<OpenJob>> openJobs({int limit = 100}) => _api.get(
    '/requests/open-jobs',
    query: {'limit': limit},
    decode: (json) => [
      for (final j in (json! as Json)['items'] as List) OpenJob.fromJson(j as Json),
    ],
  );

  /// "Not interested": the job leaves this craftsman's board.
  Future<void> hideJob(int requestId) => _api.post('/requests/$requestId/hide', decode: (_) {});

  Future<QuoteRequest> request(int id) => _api.get('/requests/$id', decode: _request);

  Future<QuoteDraft> draft(int requestId) => _api.get(
    '/requests/$requestId/quote-draft',
    decode: (json) => QuoteDraft.fromJson(json! as Json),
  );

  Future<QuoteRequest> submitQuote(int requestId, QuoteInput quote) =>
      _api.post('/requests/$requestId/quotes', body: quote.toJson(), decode: _request);

  Future<QuoteRequest> decline(int requestId, {String? reason}) =>
      _api.post('/requests/$requestId/decline', body: {'reason': ?reason}, decode: _request);

  Future<List<Job>> jobs({JobFilter filter = JobFilter.all, int limit = 50}) => _api.get(
    '/jobs',
    query: {'role': 'crafting', 'status': filter.statuses, 'limit': limit},
    decode: (json) => [for (final j in (json! as Json)['items'] as List) Job.fromJson(j as Json)],
  );

  Future<Job> job(int id) => _api.get('/jobs/$id', decode: _job);

  /// `ready`, `complete` (with the final payment) or `cancel` (with a settlement note).
  Future<Job> actOnJob(int id, String action, {Json body = const {}}) =>
      _api.post('/jobs/$id/$action', body: body, decode: _job);

  /// Cash received: the advance or another payment (never processed, backend C7).
  Future<Job> recordPayment(int id, {required String kind, required int amount, String? note}) =>
      _api.post(
        '/jobs/$id/payments',
        body: {'kind': kind, 'amount': amount, 'note': ?note},
        decode: _job,
      );

  static QuoteRequest _request(Object? json) => QuoteRequest.fromJson(json! as Json);
  static Job _job(Object? json) => Job.fromJson(json! as Json);
}

final workshopRepositoryProvider = Provider<WorkshopRepository>(
  (ref) => WorkshopRepository(ref.watch(apiClientProvider)),
);
