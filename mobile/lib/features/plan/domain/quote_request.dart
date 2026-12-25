import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';
import 'plan_result.dart';

/// Who provides the material for a made-to-order project (backend C5).
enum MaterialMode {
  craftsmanSources('craftsman_sources', 'Craftsman arranges materials'),
  buyerSupplies('buyer_supplies', 'I\'ll provide the materials'),
  mixed('mixed', 'A mix of both');

  const MaterialMode(this.api, this.label);

  final String api;
  final String label;

  static MaterialMode parse(String? value) =>
      values.where((m) => m.api == value).firstOrNull ?? craftsmanSources;
}

/// A craftsman as a request shows them (backend `CraftsmanBriefOut`).
@immutable
class CraftsmanBrief {
  const CraftsmanBrief({
    required this.id,
    required this.name,
    this.city,
    this.ratingAvg,
    this.ratingCount = 0,
  });

  factory CraftsmanBrief.fromJson(Json json) => CraftsmanBrief(
    id: json['id'] as int,
    name: json['display_name'] as String,
    city: json['city'] as String?,
    ratingAvg: (json['rating_avg'] as num?)?.toDouble(),
    ratingCount: json['rating_count'] as int? ?? 0,
  );

  final int id;
  final String name;
  final String? city;
  final double? ratingAvg;
  final int ratingCount;
}

/// One line of a quote (backend `QuoteLineOut`).
@immutable
class QuoteLine {
  const QuoteLine({
    required this.type,
    required this.description,
    required this.quantity,
    required this.amount,
    required this.inTotal,
    this.source,
  });

  factory QuoteLine.fromJson(Json json) => QuoteLine(
    type: json['line_type'] as String,
    description: json['description'] as String,
    source: json['material_source'] as String?,
    quantity: (json['quantity'] as num).toDouble(),
    amount: json['amount'] as int,
    inTotal: json['in_total'] as bool? ?? true,
  );

  /// `material`, `labour`, `delivery` or `extra`.
  final String type;
  final String description;

  /// For materials: `customer`, `craftsman` or `marketplace`.
  final String? source;
  final double quantity;
  final int amount;

  /// False for material the customer supplies.
  final bool inTotal;
}

/// A craftsman's quote (backend `QuoteOut`).
@immutable
class Quote {
  const Quote({
    required this.id,
    required this.version,
    required this.status,
    required this.labourFee,
    required this.materialEstimate,
    required this.deliveryFee,
    required this.total,
    required this.timelineDays,
    required this.validUntil,
    required this.delivers,
    this.notes,
    this.lines = const [],
  });

  factory Quote.fromJson(Json json) => Quote(
    id: json['id'] as int,
    version: json['version'] as int,
    status: json['status'] as String,
    labourFee: json['labour_fee'] as int,
    materialEstimate: json['material_estimate'] as int,
    deliveryFee: json['delivery_fee'] as int,
    total: json['total'] as int,
    timelineDays: json['timeline_days'] as int,
    validUntil: DateTime.parse(json['valid_until'] as String),
    delivers: json['leg2_method'] == 'craftsman_delivery',
    notes: json['notes'] as String?,
    lines: [for (final l in json['lines'] as List? ?? const []) QuoteLine.fromJson(l as Json)],
  );

  final int id;
  final int version;

  /// `active`, `superseded`, `accepted`, `expired`, `withdrawn` or `closed`.
  final String status;
  final int labourFee;
  final int materialEstimate;
  final int deliveryFee;
  final int total;
  final int timelineDays;
  final DateTime validUntil;

  /// The craftsman delivers the finished piece; otherwise the customer collects it.
  final bool delivers;
  final String? notes;
  final List<QuoteLine> lines;

  /// Who provides the material, in a few words.
  String get materialSummary {
    final sources = {
      for (final l in lines)
        if (l.type == 'material' && l.source != null) l.source!,
    };
    if (sources.isEmpty) return 'Materials not itemised';
    if (sources.length > 1) return 'Mixed materials';
    return switch (sources.single) {
      'customer' => 'Buyer provides materials',
      'marketplace' => 'Craftsman buys ReCraft materials',
      _ => 'Craftsman provides materials',
    };
  }
}

/// One invited craftsman and their answer (backend `InvitationOut`).
@immutable
class Invitation {
  const Invitation({
    required this.id,
    required this.craftsman,
    required this.status,
    this.expiresAt,
    this.declineReason,
    this.quote,
    this.actions = const [],
  });

  factory Invitation.fromJson(Json json) => Invitation(
    id: json['id'] as int,
    craftsman: CraftsmanBrief.fromJson(json['craftsman'] as Json),
    status: json['status'] as String,
    expiresAt: DateTime.tryParse(json['expires_at'] as String? ?? ''),
    declineReason: json['decline_reason'] as String?,
    quote: json['quote'] == null ? null : Quote.fromJson(json['quote'] as Json),
    actions: [for (final a in json['actions'] as List? ?? const []) a as String],
  );

  final int id;
  final CraftsmanBrief craftsman;

  /// `requested`, `quoted`, `declined`, `expired`, `closed` or `accepted`.
  final String status;
  final DateTime? expiresAt;
  final String? declineReason;
  final Quote? quote;

  /// What the viewer can do now, e.g. `accept`.
  final List<String> actions;

  bool get canAccept => actions.contains('accept') && quote != null;
}

/// A quote request to up to three chosen craftsmen, or a public job (backend `RequestOut`).
@immutable
class QuoteRequest {
  const QuoteRequest({
    required this.id,
    required this.status,
    required this.title,
    required this.materialMode,
    required this.createdAt,
    required this.contactNote,
    this.customerName = '',
    this.sizes = const {},
    this.description,
    this.budget,
    this.deliveryAddress,
    this.templateSlug,
    this.planId,
    this.plan,
    this.photos = const [],
    this.invitations = const [],
    this.actions = const [],
    this.jobId,
    this.isPublic = false,
    this.openUntil,
    this.quoteCount = 0,
    this.acceptingQuotes = false,
  });

  factory QuoteRequest.fromJson(Json json) => QuoteRequest(
    id: json['id'] as int,
    status: json['status'] as String,
    isPublic: json['visibility'] == 'open',
    openUntil: DateTime.tryParse(json['open_until'] as String? ?? ''),
    quoteCount: json['quote_count'] as int? ?? 0,
    acceptingQuotes: json['accepting_quotes'] as bool? ?? false,
    title: json['title'] as String,
    customerName: json['customer_name'] as String? ?? '',
    sizes: Map<String, Object?>.from(json['sizes'] as Map? ?? const {}),
    description: json['description'] as String?,
    materialMode: MaterialMode.parse(json['material_mode'] as String?),
    budget: json['budget'] as int?,
    deliveryAddress: json['delivery_address'] as String?,
    templateSlug: (json['template'] as Json?)?['slug'] as String?,
    planId: json['plan_id'] as int?,
    plan: json['plan'] == null ? null : PlanResult.fromJson(json['plan'] as Json),
    photos: Photo.list(json['images']),
    invitations: [
      for (final i in json['invitations'] as List? ?? const []) Invitation.fromJson(i as Json),
    ],
    actions: [for (final a in json['actions'] as List? ?? const []) a as String],
    jobId: json['job_id'] as int?,
    contactNote: json['contact_note'] as String? ?? '',
    createdAt: DateTime.parse(json['created_at'] as String),
  );

  final int id;

  /// `open`, `accepted`, `cancelled`, `expired` or `closed`.
  final String status;
  final String title;

  /// Who sent it, as the invited craftsman sees them.
  final String customerName;

  /// Free-form sizes of a custom request, e.g. `{'width_mm': 900}`.
  final Map<String, Object?> sizes;
  final String? description;
  final MaterialMode materialMode;
  final int? budget;
  final String? deliveryAddress;
  final String? templateSlug;
  final int? planId;
  final PlanResult? plan;
  final List<Photo> photos;
  final List<Invitation> invitations;
  final List<String> actions;
  final int? jobId;
  final String contactNote;
  final DateTime createdAt;

  /// A public job on the job board, not sent to chosen craftsmen.
  final bool isPublic;

  /// Public jobs: on the job board until then.
  final DateTime? openUntil;

  /// Craftsmen who have quoted.
  final int quoteCount;

  /// Public jobs: more craftsmen can still quote.
  final bool acceptingQuotes;

  bool get isOpen => status == 'open';

  /// The invited craftsman's own invitation (they see only theirs).
  Invitation? get myInvitation => invitations.firstOrNull;
}
