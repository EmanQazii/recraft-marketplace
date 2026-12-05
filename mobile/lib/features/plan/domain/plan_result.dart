import 'package:flutter/foundation.dart' show immutable, mapEquals;

import '../../explore/domain/common.dart';

/// Can the project be built from marketplace listings (backend E10)?
enum Verdict {
  feasible('Available'),
  possibleWithExtras('Partially Available'),
  notFeasible('Not Available');

  const Verdict(this.label);

  final String label;

  static Verdict parse(String value) => switch (value) {
    'feasible' => feasible,
    'possible_with_extras' => possibleWithExtras,
    _ => notFeasible,
  };
}

/// What to plan: a project at some sizes and quantity (backend `PlanRequest`).
@immutable
class PlanSpec {
  const PlanSpec({required this.slug, required this.params, this.quantity = 1});

  final String slug;
  final Map<String, int> params;
  final int quantity;

  PlanSpec copyWith({Map<String, int>? params, int? quantity}) =>
      PlanSpec(slug: slug, params: params ?? this.params, quantity: quantity ?? this.quantity);

  Json toJson() => {'template_slug': slug, 'params': params, 'quantity': quantity};

  @override
  bool operator ==(Object other) =>
      other is PlanSpec &&
      other.slug == slug &&
      other.quantity == quantity &&
      mapEquals(other.params, params);

  @override
  int get hashCode => Object.hash(
    slug,
    quantity,
    Object.hashAllUnordered([for (final e in params.entries) Object.hash(e.key, e.value)]),
  );
}

/// How many pieces of one part a listing or new stock covers.
@immutable
class PartCount {
  const PartCount({required this.key, required this.name, required this.pieces});

  factory PartCount.fromJson(Json json) => PartCount(
    key: json['key'] as String,
    name: json['name'] as String,
    pieces: json['pieces'] as int,
  );

  final String key;
  final String name;
  final int pieces;
}

List<PartCount> _parts(Object? json) => [
  for (final p in json as List? ?? const []) PartCount.fromJson(p as Json),
];

/// A marketplace listing the plan uses (backend `SourceOut`).
@immutable
class PlanSource {
  const PlanSource({
    required this.listingId,
    required this.sellerId,
    required this.sellerName,
    required this.title,
    required this.thicknessMm,
    required this.lengthMm,
    required this.widthMm,
    required this.grade,
    required this.unitPrice,
    required this.units,
    required this.unitsAvailable,
    required this.cost,
    required this.parts,
  });

  factory PlanSource.fromJson(Json json) => PlanSource(
    listingId: json['listing_id'] as int,
    sellerId: json['seller_id'] as int,
    sellerName: json['seller_name'] as String,
    title: json['title'] as String,
    thicknessMm: json['thickness_mm'] as int,
    lengthMm: json['length_mm'] as int,
    widthMm: json['width_mm'] as int,
    grade: Grade.parse(json['grade'] as String),
    unitPrice: json['unit_price'] as int,
    units: json['units'] as int,
    unitsAvailable: json['units_available'] as int,
    cost: json['cost'] as int,
    parts: _parts(json['parts']),
  );

  final int listingId;
  final int sellerId;
  final String sellerName;
  final String title;
  final int thicknessMm;
  final int lengthMm;
  final int widthMm;
  final Grade grade;
  final int unitPrice;

  /// Units of the listing the plan needs, of [unitsAvailable].
  final int units;
  final int unitsAvailable;
  final int cost;
  final List<PartCount> parts;
}

/// Parts no listing covers, priced new and bought elsewhere (backend `NewItemOut`).
@immutable
class MissingMaterial {
  const MissingMaterial({
    required this.name,
    required this.unit,
    required this.units,
    required this.cost,
    required this.parts,
    this.priceIsEstimate = true,
  });

  factory MissingMaterial.fromJson(Json json) => MissingMaterial(
    name: json['name'] as String,
    unit: json['unit'] as String,
    units: json['units'] as int,
    cost: json['cost'] as int,
    parts: _parts(json['parts']),
    priceIsEstimate: json['price_is_estimate'] as bool? ?? true,
  );

  final String name;
  final String unit;
  final int units;
  final int cost;
  final List<PartCount> parts;
  final bool priceIsEstimate;
}

/// Hardware and finishes in a plan, bought elsewhere (backend `ExtraOut` of a plan).
@immutable
class PlanExtra {
  const PlanExtra({required this.name, required this.quantity, this.cost, this.notes});

  factory PlanExtra.fromJson(Json json) => PlanExtra(
    name: json['name'] as String,
    quantity: (json['quantity'] as num).toDouble(),
    cost: json['cost'] as int?,
    notes: json['notes'] as String?,
  );

  final String name;
  final double quantity;
  final int? cost;
  final String? notes;
}

/// The cost breakdown in rupees (backend `CostsOut`).
@immutable
class PlanCosts {
  const PlanCosts({
    required this.material,
    required this.missing,
    required this.extras,
    required this.delivery,
    required this.total,
  });

  factory PlanCosts.fromJson(Json json) => PlanCosts(
    material: json['material'] as int,
    missing: json['missing'] as int,
    extras: json['extras'] as int,
    delivery: json['delivery'] as int,
    total: json['total'] as int,
  );

  final int material;
  final int missing;
  final int extras;
  final int delivery;
  final int total;
}

/// What the planner found (backend `PlanResult`).
@immutable
class PlanResult {
  const PlanResult({
    required this.slug,
    required this.title,
    required this.params,
    required this.quantity,
    required this.verdict,
    required this.costs,
    this.reasons = const [],
    this.problems = const [],
    this.sources = const [],
    this.missing = const [],
    this.extras = const [],
    this.sellerCount = 0,
    this.hasDestination = false,
  });

  factory PlanResult.fromJson(Json json) => PlanResult(
    slug: json['template_slug'] as String,
    title: json['template_title'] as String,
    params: {for (final e in (json['params'] as Json).entries) e.key: (e.value as num).toInt()},
    quantity: json['quantity'] as int,
    verdict: Verdict.parse(json['verdict'] as String),
    reasons: [for (final r in json['reasons'] as List? ?? const []) r as String],
    problems: [
      for (final p in json['problems'] as List? ?? const [])
        (p as Json)['message'] as String? ?? p.toString(),
    ],
    sources: [for (final s in json['sources'] as List? ?? const []) PlanSource.fromJson(s as Json)],
    missing: [
      for (final m in json['missing'] as List? ?? const []) MissingMaterial.fromJson(m as Json),
    ],
    extras: [for (final e in json['extras'] as List? ?? const []) PlanExtra.fromJson(e as Json)],
    costs: PlanCosts.fromJson(json['costs'] as Json),
    sellerCount: json['seller_count'] as int? ?? 0,
    hasDestination: ((json['destination'] as Json?)?['kind'] ?? 'none') != 'none',
  );

  final String slug;
  final String title;
  final Map<String, int> params;
  final int quantity;
  final Verdict verdict;

  /// Plain-language explanations from the planner.
  final List<String> reasons;

  /// Sizes outside the allowed range, if any.
  final List<String> problems;
  final List<PlanSource> sources;
  final List<MissingMaterial> missing;
  final List<PlanExtra> extras;
  final PlanCosts costs;
  final int sellerCount;

  /// False when no pin was known, so delivery was not estimated.
  final bool hasDestination;

  PlanSpec get spec => PlanSpec(slug: slug, params: params, quantity: quantity);
}

/// A plan saved with `POST /plans` (backend `SavedPlanOut`).
@immutable
class SavedPlan {
  const SavedPlan({required this.id, required this.createdAt, required this.plan});

  factory SavedPlan.fromJson(Json json) => SavedPlan(
    id: json['id'] as int,
    createdAt: DateTime.parse(json['created_at'] as String),
    plan: PlanResult.fromJson(json['plan'] as Json),
  );

  final int id;
  final DateTime createdAt;
  final PlanResult plan;
}

/// Where a saved plan stands in "My Projects".
enum ProjectStage {
  saved('Saved'),
  requested('Quotes Requested'),
  inProgress('In Progress'),
  closed('Closed');

  const ProjectStage(this.label);

  final String label;
}

/// The newest quote request made from a plan.
@immutable
class PlanRequestBrief {
  const PlanRequestBrief({required this.id, required this.status, this.jobId});

  factory PlanRequestBrief.fromJson(Json json) => PlanRequestBrief(
    id: json['id'] as int,
    status: json['status'] as String,
    jobId: json['job_id'] as int?,
  );

  final int id;
  final String status;
  final int? jobId;
}

/// One saved plan in "My Projects" (backend `SavedPlanCard` from `GET /plans`).
@immutable
class SavedPlanCard {
  const SavedPlanCard({
    required this.id,
    required this.createdAt,
    required this.slug,
    required this.title,
    required this.params,
    required this.quantity,
    required this.verdict,
    required this.totalCost,
    required this.matchedCount,
    required this.missingCount,
    this.coverUrl,
    this.request,
  });

  factory SavedPlanCard.fromJson(Json json) => SavedPlanCard(
    id: json['id'] as int,
    createdAt: DateTime.parse(json['created_at'] as String),
    slug: json['template_slug'] as String,
    title: json['template_title'] as String,
    coverUrl: json['cover_image_url'] as String?,
    params: {for (final e in (json['params'] as Json).entries) e.key: (e.value as num).toInt()},
    quantity: json['quantity'] as int,
    verdict: Verdict.parse(json['verdict'] as String),
    totalCost: json['total_cost'] as int,
    matchedCount: json['matched_count'] as int,
    missingCount: json['missing_count'] as int,
    request: json['request'] == null ? null : PlanRequestBrief.fromJson(json['request'] as Json),
  );

  final int id;
  final DateTime createdAt;
  final String slug;
  final String title;
  final String? coverUrl;
  final Map<String, int> params;
  final int quantity;
  final Verdict verdict;
  final int totalCost;
  final int matchedCount;
  final int missingCount;
  final PlanRequestBrief? request;

  PlanSpec get spec => PlanSpec(slug: slug, params: params, quantity: quantity);

  ProjectStage get stage => switch (request?.status) {
    null => ProjectStage.saved,
    'open' => ProjectStage.requested,
    'accepted' => ProjectStage.inProgress,
    _ => request?.jobId != null ? ProjectStage.inProgress : ProjectStage.closed,
  };
}
