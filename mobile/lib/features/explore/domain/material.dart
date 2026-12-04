import 'package:flutter/foundation.dart' show immutable;

import 'common.dart';

/// A material category with its types (backend `MaterialCategoryOut`), e.g. Solid Wood with
/// Pine, Fir, Sheesham.
@immutable
class MaterialCategory {
  const MaterialCategory({
    required this.id,
    required this.slug,
    required this.name,
    required this.types,
  });

  factory MaterialCategory.fromJson(Json json) => MaterialCategory(
    id: json['id'] as int,
    slug: json['slug'] as String,
    name: json['name'] as String,
    types: [for (final t in json['types'] as List) MaterialType.fromJson(t as Json)],
  );

  final int id;
  final String slug;
  final String name;
  final List<MaterialType> types;
}

@immutable
class MaterialType {
  const MaterialType({required this.id, required this.slug, required this.name});

  factory MaterialType.fromJson(Json json) => MaterialType(
    id: json['id'] as int,
    slug: json['slug'] as String,
    name: json['name'] as String,
  );

  final int id;
  final String slug;
  final String name;
}

/// Who sells a listing.
@immutable
class SellerSummary {
  const SellerSummary({
    required this.id,
    required this.name,
    this.city,
    this.offersDelivery = false,
    this.activeListings,
    this.memberSince,
  });

  factory SellerSummary.fromJson(Json json) => SellerSummary(
    id: json['id'] as int,
    name: json['business_name'] as String,
    city: json['city'] as String?,
    offersDelivery: json['offers_delivery'] as bool? ?? false,
    activeListings: json['active_listings'] as int?,
    memberSince: DateTime.tryParse(json['member_since'] as String? ?? ''),
  );

  final int id;
  final String name;
  final String? city;
  final bool offersDelivery;
  final int? activeListings;
  final DateTime? memberSince;
}

/// A material listing: the card fields, plus the detail fields when loaded from
/// `GET /listings/{id}`.
@immutable
class Listing {
  const Listing({
    required this.id,
    required this.title,
    required this.typeId,
    required this.typeName,
    required this.categorySlug,
    required this.lengthMm,
    required this.widthMm,
    required this.thicknessMm,
    required this.grade,
    required this.price,
    required this.quantity,
    required this.inStock,
    required this.deliveryAvailable,
    required this.seller,
    this.colour,
    this.finish,
    this.photos = const [],
    this.distanceKm,
    this.description,
    this.weightKg,
    this.withinDeliveryRadius,
    this.isOwn = false,
    this.distanceNote,
  });

  factory Listing.fromJson(Json json) {
    final type = json['material_type'] as Json;
    final images = json['images'] != null
        ? Photo.list(json['images'])
        : [?Photo.maybe(json['image'])];
    return Listing(
      id: json['id'] as int,
      title: json['title'] as String,
      typeId: type['id'] as int,
      typeName: type['name'] as String,
      categorySlug: type['category_slug'] as String,
      lengthMm: json['length_mm'] as int,
      widthMm: json['width_mm'] as int,
      thicknessMm: json['thickness_mm'] as int,
      grade: Grade.parse(json['grade'] as String),
      colour: json['colour'] as String?,
      finish: json['finish'] as String?,
      price: json['price'] as int,
      quantity: json['quantity'] as int,
      inStock: json['in_stock'] as bool,
      deliveryAvailable: json['delivery_available'] as bool,
      photos: images,
      seller: SellerSummary.fromJson(json['seller'] as Json),
      distanceKm: (json['distance_km'] as num?)?.toDouble(),
      description: json['description'] as String?,
      weightKg: (json['weight_kg'] as num?)?.toDouble(),
      withinDeliveryRadius: json['within_delivery_radius'] as bool?,
      isOwn: json['is_own'] as bool? ?? false,
      distanceNote: json['distance_note'] as String?,
    );
  }

  final int id;
  final String title;
  final int typeId;
  final String typeName;
  final String categorySlug;
  final int lengthMm;
  final int widthMm;
  final int thicknessMm;
  final Grade grade;
  final String? colour;
  final String? finish;

  /// Rupees per piece.
  final int price;
  final int quantity;
  final bool inStock;
  final bool deliveryAvailable;
  final List<Photo> photos;
  final SellerSummary seller;
  final double? distanceKm;

  // Detail only.
  final String? description;
  final double? weightKg;
  final bool? withinDeliveryRadius;
  final bool isOwn;
  final String? distanceNote;

  Photo? get cover => photos.isEmpty ? null : photos.first;
}
