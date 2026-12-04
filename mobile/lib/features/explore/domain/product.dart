import 'package:flutter/foundation.dart' show immutable;

import 'common.dart';

/// The craftsman who made a product.
@immutable
class MakerSummary {
  const MakerSummary({
    required this.id,
    required this.name,
    this.city,
    this.ratingAvg,
    this.ratingCount = 0,
  });

  factory MakerSummary.fromJson(Json json) => MakerSummary(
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

/// A finished product: card fields, plus detail fields from `GET /products/{id}`.
@immutable
class Product {
  const Product({
    required this.id,
    required this.title,
    required this.category,
    required this.price,
    required this.quantity,
    required this.inStock,
    required this.deliveryAvailable,
    required this.maker,
    this.lengthMm,
    this.widthMm,
    this.heightMm,
    this.ratingAvg,
    this.ratingCount = 0,
    this.photos = const [],
    this.distanceKm,
    this.reclaimed = false,
    this.reclaimedVerified = false,
    this.reusedKg,
    this.description,
    this.safetyNote,
    this.isOwn = false,
  });

  factory Product.fromJson(Json json) {
    final images = json['images'] != null
        ? Photo.list(json['images'])
        : [?Photo.maybe(json['image'])];
    // The card has booleans; the detail has a "reclaimed" object (or null).
    final reclaimed = json['reclaimed'];
    final reclaimedInfo = reclaimed is Map<String, dynamic> ? reclaimed : null;
    return Product(
      id: json['id'] as int,
      title: json['title'] as String,
      category: Category.fromJson(json['category'] as Json),
      price: json['price'] as int,
      quantity: json['quantity'] as int,
      inStock: json['in_stock'] as bool,
      deliveryAvailable: json['delivery_available'] as bool,
      maker: MakerSummary.fromJson(json['craftsman'] as Json),
      lengthMm: json['length_mm'] as int?,
      widthMm: json['width_mm'] as int?,
      heightMm: json['height_mm'] as int?,
      ratingAvg: (json['rating_avg'] as num?)?.toDouble(),
      ratingCount: json['rating_count'] as int? ?? 0,
      photos: images,
      distanceKm: (json['distance_km'] as num?)?.toDouble(),
      reclaimed: reclaimed == true || reclaimedInfo != null,
      reclaimedVerified:
          json['reclaimed_verified'] as bool? ?? reclaimedInfo?['verified'] as bool? ?? false,
      reusedKg: (reclaimedInfo?['reused_kg'] as num?)?.toDouble(),
      description: json['description'] as String?,
      safetyNote: json['safety_note'] as String?,
      isOwn: json['is_own'] as bool? ?? false,
    );
  }

  final int id;
  final String title;
  final Category category;
  final int price;
  final int quantity;
  final bool inStock;
  final bool deliveryAvailable;
  final MakerSummary maker;
  final int? lengthMm;
  final int? widthMm;
  final int? heightMm;
  final double? ratingAvg;
  final int ratingCount;
  final List<Photo> photos;
  final double? distanceKm;

  /// Made from reclaimed material (C19); verified when an admin checked a source.
  final bool reclaimed;
  final bool reclaimedVerified;
  final double? reusedKg;

  // Detail only.
  final String? description;
  final String? safetyNote;
  final bool isOwn;

  Photo? get cover => photos.isEmpty ? null : photos.first;
}
