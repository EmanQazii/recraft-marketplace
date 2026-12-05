import 'package:flutter/foundation.dart' show immutable;

import 'common.dart';

/// A craftsman in the directory, plus profile fields from `GET /craftsmen/{id}`.
@immutable
class Craftsman {
  const Craftsman({
    required this.id,
    required this.name,
    required this.isAvailable,
    required this.skills,
    this.city,
    this.yearsExperience,
    this.ratingAvg,
    this.ratingCount = 0,
    this.distanceKm,
    this.offersDelivery = false,
    this.cover,
    this.labourFee,
    this.bio,
    this.memberSince,
    this.portfolio = const [],
    this.services = const [],
  });

  factory Craftsman.fromJson(Json json) => Craftsman(
    id: json['id'] as int,
    name: json['display_name'] as String,
    city: json['city'] as String?,
    yearsExperience: json['years_experience'] as int?,
    isAvailable: json['is_available'] as bool? ?? false,
    skills: [for (final s in json['skills'] as List? ?? const []) Category.fromJson(s as Json)],
    ratingAvg: (json['rating_avg'] as num?)?.toDouble(),
    ratingCount: json['rating_count'] as int? ?? 0,
    distanceKm: (json['distance_km'] as num?)?.toDouble(),
    offersDelivery: json['offers_delivery'] as bool? ?? false,
    cover: Photo.maybe(json['cover']),
    labourFee: json['labour_fee'] as int?,
    bio: json['bio'] as String?,
    memberSince: DateTime.tryParse(json['member_since'] as String? ?? ''),
    portfolio: [
      for (final p in json['portfolio'] as List? ?? const []) PortfolioItem.fromJson(p as Json),
    ],
    services: [
      for (final s in json['services'] as List? ?? const []) ServiceOffer.fromJson(s as Json),
    ],
  );

  final int id;
  final String name;
  final String? city;
  final int? yearsExperience;
  final bool isAvailable;
  final List<Category> skills;
  final double? ratingAvg;
  final int ratingCount;
  final double? distanceKm;
  final bool offersDelivery;

  /// Primary photo of their newest portfolio item.
  final Photo? cover;

  /// Their rate for a project, when the directory was asked for one (`?template=`).
  final int? labourFee;

  // Profile only.
  final String? bio;
  final DateTime? memberSince;
  final List<PortfolioItem> portfolio;
  final List<ServiceOffer> services;

  String? get mainSkill => skills.isEmpty ? null : skills.first.name;
}

@immutable
class PortfolioItem {
  const PortfolioItem({
    required this.id,
    required this.title,
    this.description,
    this.photos = const [],
  });

  factory PortfolioItem.fromJson(Json json) => PortfolioItem(
    id: json['id'] as int,
    title: json['title'] as String,
    description: json['description'] as String?,
    photos: Photo.list(json['images']),
  );

  final int id;
  final String title;
  final String? description;
  final List<Photo> photos;
}

@immutable
class ServiceOffer {
  const ServiceOffer({required this.id, required this.title, this.description, this.basePrice});

  factory ServiceOffer.fromJson(Json json) => ServiceOffer(
    id: json['id'] as int,
    title: json['title'] as String,
    description: json['description'] as String?,
    basePrice: json['base_price'] as int?,
  );

  final int id;
  final String title;
  final String? description;
  final int? basePrice;
}
