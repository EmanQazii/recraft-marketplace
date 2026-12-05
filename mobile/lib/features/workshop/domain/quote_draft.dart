import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';
import '../../plan/domain/quote_request.dart';

/// A prefilled quote from `GET /requests/{id}/quote-draft`: labour from the craftsman's rate,
/// material lines planned to their workshop, extras and the delivery line. Nothing is saved.
@immutable
class QuoteDraft {
  const QuoteDraft({
    required this.labourNote,
    required this.materials,
    required this.extras,
    required this.delivers,
    required this.deliveryFee,
    required this.deliveryNote,
    required this.validHours,
    this.labourFee,
  });

  factory QuoteDraft.fromJson(Json json) => QuoteDraft(
    labourFee: json['labour_fee'] as int?,
    labourNote: json['labour_note'] as String? ?? '',
    materials: [for (final m in json['materials'] as List? ?? const []) Json.from(m as Map)],
    extras: [for (final e in json['extras'] as List? ?? const []) Json.from(e as Map)],
    delivers: json['leg2_method'] == 'craftsman_delivery',
    deliveryFee: json['delivery_fee'] as int? ?? 0,
    deliveryNote: json['delivery_note'] as String? ?? '',
    validHours: json['valid_hours'] as int? ?? 72,
  );

  /// The craftsman's rate for the project times the quantity; null without a rate.
  final int? labourFee;
  final String labourNote;

  /// Backend `MaterialLineIn` maps, sent back as they are (or with another source).
  final List<Json> materials;
  final List<Json> extras;
  final bool delivers;
  final int deliveryFee;
  final String deliveryNote;
  final int validHours;
}

/// Who gets the materials, as the Figma "Material Arrangement" choice.
enum MaterialArrangement {
  buyer('Buyer Provides Materials'),
  craftsman('I Can Arrange Missing Materials');

  const MaterialArrangement(this.label);

  final String label;

  /// The choices the request's material mode allows (backend C5).
  static List<MaterialArrangement> allowedFor(MaterialMode mode) => switch (mode) {
    MaterialMode.buyerSupplies => const [buyer],
    MaterialMode.craftsmanSources => const [craftsman],
    MaterialMode.mixed => values,
  };
}

/// What the quote form sends (backend `QuoteIn`).
@immutable
class QuoteInput {
  const QuoteInput({
    required this.labourFee,
    required this.materials,
    required this.extras,
    required this.delivers,
    required this.deliveryFee,
    required this.timelineDays,
    required this.offcutConsent,
    this.notes,
  });

  /// The draft's lines, with every material line moved to the buyer when they supply it.
  factory QuoteInput.from(
    QuoteDraft draft, {
    required MaterialArrangement arrangement,
    required int labourFee,
    required bool delivers,
    required int deliveryFee,
    required int timelineDays,
    required bool offcutConsent,
    String? notes,
  }) => QuoteInput(
    labourFee: labourFee,
    materials: [
      for (final m in draft.materials)
        arrangement == MaterialArrangement.buyer ? {...m, 'source': 'customer'} : m,
    ],
    extras: draft.extras,
    delivers: delivers,
    deliveryFee: delivers ? deliveryFee : 0,
    timelineDays: timelineDays,
    offcutConsent: offcutConsent,
    notes: notes,
  );

  final int labourFee;
  final List<Json> materials;
  final List<Json> extras;
  final bool delivers;
  final int deliveryFee;
  final int timelineDays;
  final bool offcutConsent;
  final String? notes;

  /// Material the craftsman charges for: the buyer's own material is not in the total.
  int get materialTotal => materials
      .where((m) => m['source'] != 'customer')
      .fold(0, (sum, m) => sum + (m['amount'] as num).toInt());

  int get extrasTotal => extras.fold(0, (sum, e) => sum + (e['amount'] as num).toInt());

  int get total => labourFee + materialTotal + extrasTotal + (delivers ? deliveryFee : 0);

  Json toJson() => {
    'labour_fee': labourFee,
    'materials': materials,
    'extras': extras,
    'leg2_method': delivers ? 'craftsman_delivery' : 'collect',
    'delivery_fee': delivers ? deliveryFee : 0,
    'timeline_days': timelineDays,
    'notes': notes,
    'offcut_relist_consent': offcutConsent,
  };
}
