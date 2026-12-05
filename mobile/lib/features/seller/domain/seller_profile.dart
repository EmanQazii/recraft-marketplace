import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';

/// The parts of the seller profile the workspace uses (backend `SellerProfileOut`).
@immutable
class SellerProfile {
  const SellerProfile({
    required this.id,
    required this.businessName,
    required this.offersDelivery,
    required this.hasLocation,
    this.city,
    this.address,
  });

  factory SellerProfile.fromJson(Json json) => SellerProfile(
    id: json['id'] as int,
    businessName: json['business_name'] as String,
    offersDelivery: json['offers_delivery'] as bool? ?? false,
    hasLocation: json['location'] != null,
    city: json['city'] as String?,
    address: json['address_text'] as String?,
  );

  final int id;
  final String businessName;

  /// The default for a new listing's "Delivery available".
  final bool offersDelivery;

  /// Listings take their pickup pin from the profile; none means they cannot be submitted.
  final bool hasLocation;
  final String? city;
  final String? address;

  /// "Gulgasht, Multan".
  String? get place {
    final parts = [?address, ?city].where((p) => p.trim().isNotEmpty).toList();
    return parts.isEmpty ? null : parts.join(', ');
  }
}

/// The counts on the workspace overview, from `GET /me/stats`.
@immutable
class SellerStats {
  const SellerStats({required this.listingsByStatus, required this.ordersByStatus});

  factory SellerStats.fromJson(Json json) => SellerStats(
    listingsByStatus: Map<String, int>.from(json['listings_by_status'] as Map? ?? const {}),
    ordersByStatus: Map<String, int>.from(json['orders_by_status'] as Map? ?? const {}),
  );

  final Map<String, int> listingsByStatus;
  final Map<String, int> ordersByStatus;

  int get activeListings => listingsByStatus['active'] ?? 0;

  /// New requests waiting for the seller's answer.
  int get pendingRequests => ordersByStatus['placed'] ?? 0;
}
