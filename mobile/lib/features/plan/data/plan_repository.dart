import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../../explore/domain/craftsman.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';
import '../domain/quote_request.dart';

/// Projects, plans and quote requests: everything the Plan tab talks to.
class PlanRepository {
  PlanRepository(this._api);

  final ApiClient _api;

  static const pageSize = 20;

  // ---------- projects ----------

  /// Published projects. [sort] is `title`, `newest` or `quickest`.
  Future<ResultPage<ProjectCard>> projects({
    String? query,
    String? category,
    String sort = 'title',
    int offset = 0,
    int limit = pageSize,
  }) {
    final words = query?.trim();
    return _api.get(
      '/projects',
      query: {
        if (words != null && words.isNotEmpty) 'q': words,
        'category': ?category,
        'sort': sort,
        'limit': limit,
        'offset': offset,
      },
      decode: (json) => ResultPage.fromJson(json! as Json, ProjectCard.fromJson),
    );
  }

  /// Projects ranked for the buyer: buildable from nearby listings first.
  Future<List<ProjectCard>> forMe({int limit = 10}) => _api.get(
    '/projects/for-me',
    query: {'limit': limit},
    decode: (json) => [
      for (final p in (json! as Json)['items'] as List) ProjectCard.fromJson(p as Json),
    ],
  );

  Future<ProjectDetail> project(String slug) =>
      _api.get('/projects/$slug', decode: (json) => ProjectDetail.fromJson(json! as Json));

  // ---------- plans ----------

  /// Plans [spec] without saving anything.
  Future<PlanResult> preview(PlanSpec spec) => _api.post(
    '/plans/preview',
    body: spec.toJson(),
    decode: (json) => PlanResult.fromJson(json! as Json),
  );

  /// Plans [spec] again and saves it; quote requests need a saved plan.
  Future<SavedPlan> save(PlanSpec spec) =>
      _api.post('/plans', body: spec.toJson(), decode: (json) => SavedPlan.fromJson(json! as Json));

  Future<SavedPlan> plan(int id) =>
      _api.get('/plans/$id', decode: (json) => SavedPlan.fromJson(json! as Json));

  /// The buyer's saved plans, newest first.
  Future<List<SavedPlanCard>> myPlans({int limit = 50}) => _api.get(
    '/plans',
    query: {'limit': limit},
    decode: (json) => [
      for (final p in (json! as Json)['items'] as List) SavedPlanCard.fromJson(p as Json),
    ],
  );

  // ---------- craftsmen ----------

  /// Craftsmen ranked for a project: its skill first, then distance and rating. Each card
  /// carries the craftsman's labour rate for it, if they set one.
  Future<List<Craftsman>> craftsmenFor(String slug, {String? query}) {
    final words = query?.trim();
    return _api.get(
      '/craftsmen',
      query: {'template': slug, if (words != null && words.isNotEmpty) 'q': words, 'limit': 30},
      decode: (json) => [
        for (final c in (json! as Json)['items'] as List) Craftsman.fromJson(c as Json),
      ],
    );
  }

  // ---------- quote requests ----------

  /// Sends a request for [planId] to up to three craftsmen, or posts it as a public job
  /// ([publicJob]) that every approved craftsman nearby can quote.
  Future<QuoteRequest> sendRequest({
    required int planId,
    required List<int> craftsmanIds,
    bool publicJob = false,
    required MaterialMode materialMode,
    String? description,
    int? budget,
    String? deliveryAddress,
  }) => _api.post(
    '/requests',
    body: {
      'request_type': 'template',
      'plan_id': planId,
      'visibility': publicJob ? 'open' : 'direct',
      'craftsman_ids': publicJob ? const <int>[] : craftsmanIds,
      'material_mode': materialMode.api,
      'description': ?description,
      'budget': ?budget,
      'delivery_address': ?deliveryAddress,
    },
    decode: (json) => QuoteRequest.fromJson(json! as Json),
  );

  /// Adds a reference photo to a request.
  Future<QuoteRequest> addPhoto(int requestId, String path) async => _api.post(
    '/requests/$requestId/images',
    body: FormData.fromMap({'file': await MultipartFile.fromFile(path)}),
    decode: (json) => QuoteRequest.fromJson(json! as Json),
  );

  Future<QuoteRequest> request(int id) =>
      _api.get('/requests/$id', decode: (json) => QuoteRequest.fromJson(json! as Json));

  Future<QuoteRequest> cancelRequest(int id) =>
      _api.post('/requests/$id/cancel', decode: (json) => QuoteRequest.fromJson(json! as Json));

  /// Accepts one quote. The job is created and the other invitations close.
  Future<QuoteRequest> acceptQuote(int quoteId) => _api.post(
    '/quotes/$quoteId/accept',
    decode: (json) => QuoteRequest.fromJson((json! as Json)['request'] as Json),
  );
}

final planRepositoryProvider = Provider<PlanRepository>(
  (ref) => PlanRepository(ref.watch(apiClientProvider)),
);
