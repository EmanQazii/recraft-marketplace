import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';
import '../../plan/domain/quote_request.dart';

/// A public job on the craftsman's job board (backend `OpenJobOut`).
@immutable
class OpenJob {
  const OpenJob({
    required this.id,
    required this.title,
    required this.materialMode,
    required this.distanceKm,
    required this.customerName,
    required this.quoteCount,
    required this.openUntil,
    required this.createdAt,
    this.isCustom = false,
    this.description,
    this.templateTitle,
    this.budget,
    this.deliveryArea,
    this.imageUrl,
    this.matchesServices = false,
  });

  factory OpenJob.fromJson(Json json) => OpenJob(
    id: json['id'] as int,
    title: json['title'] as String,
    isCustom: json['request_type'] == 'custom',
    description: json['description'] as String?,
    templateTitle: (json['template'] as Json?)?['title'] as String?,
    materialMode: MaterialMode.parse(json['material_mode'] as String?),
    budget: json['budget'] as int?,
    distanceKm: (json['distance_km'] as num).toDouble(),
    deliveryArea: json['delivery_area'] as String?,
    customerName: json['customer_name'] as String? ?? '',
    imageUrl: json['image_url'] as String?,
    quoteCount: json['quote_count'] as int? ?? 0,
    openUntil: DateTime.parse(json['open_until'] as String),
    matchesServices: json['matches_services'] as bool? ?? false,
    createdAt: DateTime.parse(json['created_at'] as String),
  );

  final int id;
  final String title;
  final bool isCustom;
  final String? description;
  final String? templateTitle;
  final MaterialMode materialMode;
  final int? budget;

  /// Straight line from the workshop to the delivery pin.
  final double distanceKm;
  final String? deliveryArea;
  final String customerName;
  final String? imageUrl;
  final int quoteCount;
  final DateTime openUntil;

  /// A template job for a project the craftsman has a rate for.
  final bool matchesServices;
  final DateTime createdAt;
}
