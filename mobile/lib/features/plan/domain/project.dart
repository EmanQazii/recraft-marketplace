import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';
import 'plan_result.dart';

/// How hard a project is (backend `easy`, `medium`, `hard`).
enum Difficulty {
  easy('Easy'),
  medium('Intermediate'),
  hard('Advanced');

  const Difficulty(this.label);

  final String label;

  static Difficulty parse(String? value) =>
      values.where((d) => d.name == value).firstOrNull ?? Difficulty.easy;
}

/// A project idea (backend `ProjectCard`, and `ProjectForMe` from `/projects/for-me`, which
/// adds the verdict and estimated cost at the default sizes).
@immutable
class ProjectCard {
  const ProjectCard({
    required this.id,
    required this.slug,
    required this.title,
    required this.category,
    required this.difficulty,
    this.estHours,
    this.tags = const [],
    this.coverUrl,
    this.coverIsIllustration = false,
    this.partCount = 0,
    this.verdict,
    this.totalCost,
  });

  factory ProjectCard.fromJson(Json json) => ProjectCard(
    id: json['id'] as int,
    slug: json['slug'] as String,
    title: json['title'] as String,
    category: Category.fromJson(json['category'] as Json),
    difficulty: Difficulty.parse(json['difficulty'] as String?),
    estHours: (json['est_hours'] as num?)?.toDouble(),
    tags: [for (final t in json['tags'] as List? ?? const []) t as String],
    coverUrl: json['cover_image_url'] as String?,
    coverIsIllustration: json['cover_is_illustration'] as bool? ?? false,
    partCount: json['part_count'] as int? ?? 0,
    verdict: json['verdict'] == null ? null : Verdict.parse(json['verdict'] as String),
    totalCost: json['total_cost'] as int?,
  );

  final int id;
  final String slug;
  final String title;
  final Category category;
  final Difficulty difficulty;
  final double? estHours;
  final List<String> tags;
  final String? coverUrl;

  /// Shows an "Illustration" label on the cover.
  final bool coverIsIllustration;
  final int partCount;

  /// For-me only: can it be built from listings near you, and the estimated total.
  final Verdict? verdict;
  final int? totalCost;
}

/// A size the buyer can change, in millimetres (backend `ParameterOut`).
@immutable
class SizeParameter {
  const SizeParameter({
    required this.key,
    required this.label,
    required this.min,
    required this.max,
    required this.defaultValue,
    required this.step,
    this.unit = 'mm',
  });

  factory SizeParameter.fromJson(Json json) => SizeParameter(
    key: json['key'] as String,
    label: json['label'] as String,
    unit: json['unit'] as String? ?? 'mm',
    min: json['min'] as int,
    max: json['max'] as int,
    defaultValue: json['default'] as int,
    step: json['step'] as int,
  );

  final String key;
  final String label;
  final String unit;
  final int min;
  final int max;
  final int defaultValue;
  final int step;

  /// [value] snapped to a step inside the range.
  int snap(num value) {
    final steps = ((value - min) / step).round();
    return (min + steps * step).clamp(min, max);
  }
}

/// One cut part of a project (backend `PartOut`).
@immutable
class ProjectPart {
  const ProjectPart({
    required this.key,
    required this.name,
    required this.materialName,
    required this.thicknessMm,
    required this.quantity,
    required this.lengthMm,
    required this.widthMm,
  });

  factory ProjectPart.fromJson(Json json) => ProjectPart(
    key: json['key'] as String,
    name: json['name'] as String,
    materialName: json['material_category_name'] as String,
    thicknessMm: json['thickness_mm'] as int,
    quantity: json['quantity'] as int,
    lengthMm: json['default_length_mm'] as int,
    widthMm: json['default_width_mm'] as int,
  );

  final String key;
  final String name;
  final String materialName;
  final int thicknessMm;
  final int quantity;

  /// At the default sizes.
  final int lengthMm;
  final int widthMm;
}

/// Hardware and finishes bought elsewhere (backend `ExtraOut` of a project).
@immutable
class ProjectExtra {
  const ProjectExtra({
    required this.name,
    required this.quantity,
    this.notes,
    this.unitPrice,
    this.priceIsEstimate = true,
  });

  factory ProjectExtra.fromJson(Json json) => ProjectExtra(
    name: json['name'] as String,
    quantity: (json['quantity'] as num).toDouble(),
    notes: json['notes'] as String?,
    unitPrice: json['est_unit_price'] as int?,
    priceIsEstimate: json['price_is_estimate'] as bool? ?? true,
  );

  final String name;
  final double quantity;
  final String? notes;
  final int? unitPrice;
  final bool priceIsEstimate;
}

/// `GET /projects/{slug}`.
@immutable
class ProjectDetail {
  const ProjectDetail({
    required this.card,
    required this.safetyNote,
    this.description,
    this.parameters = const [],
    this.parts = const [],
    this.steps = const [],
    this.extras = const [],
    this.estimateNote,
  });

  factory ProjectDetail.fromJson(Json json) => ProjectDetail(
    card: ProjectCard.fromJson(json),
    description: json['description'] as String?,
    safetyNote: json['safety_note'] as String? ?? '',
    parameters: [
      for (final p in json['parameters'] as List? ?? const []) SizeParameter.fromJson(p as Json),
    ],
    parts: [for (final p in json['parts'] as List? ?? const []) ProjectPart.fromJson(p as Json)],
    steps: [for (final s in json['steps'] as List? ?? const []) s as String],
    extras: [for (final e in json['extras'] as List? ?? const []) ProjectExtra.fromJson(e as Json)],
    estimateNote: json['estimate_note'] as String?,
  );

  final ProjectCard card;
  final String? description;
  final String safetyNote;
  final List<SizeParameter> parameters;
  final List<ProjectPart> parts;
  final List<String> steps;
  final List<ProjectExtra> extras;
  final String? estimateNote;

  String get slug => card.slug;
  String get title => card.title;

  Map<String, int> get defaults => {for (final p in parameters) p.key: p.defaultValue};
}
