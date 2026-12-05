import 'package:flutter/foundation.dart';

import '../../../core/location/geo_pin.dart';
import '../../account/domain/capabilities.dart';
import '../../explore/domain/common.dart';

/// The roles chosen on "Choose role".
enum ApplicationRole {
  seller([ProfileKind.seller]),
  craftsman([ProfileKind.craftsman]),
  both([ProfileKind.seller, ProfileKind.craftsman]);

  const ApplicationRole(this.kinds);

  final List<ProfileKind> kinds;

  bool includes(ProfileKind kind) => kinds.contains(kind);

  static ApplicationRole of(Set<ProfileKind> kinds) => kinds.length == 2
      ? both
      : kinds.single == ProfileKind.seller
      ? seller
      : craftsman;
}

/// The delivery settings sellers and craftsmen share (backend `DeliverySettings`).
@immutable
class DeliverySettings {
  const DeliverySettings({this.offersDelivery = false, this.radiusKm, this.baseFee, this.feePerKm});

  factory DeliverySettings.fromJson(Json json) => DeliverySettings(
    offersDelivery: json['offers_delivery'] as bool? ?? false,
    radiusKm: json['delivery_radius_km'] as int?,
    baseFee: json['delivery_base_fee'] as int?,
    feePerKm: json['delivery_fee_per_km'] as int?,
  );

  final bool offersDelivery;
  final int? radiusKm;
  final int? baseFee;
  final int? feePerKm;

  Json toJson() => {
    'offers_delivery': offersDelivery,
    'delivery_radius_km': offersDelivery ? radiusKm : null,
    'delivery_base_fee': offersDelivery ? baseFee : null,
    'delivery_fee_per_km': offersDelivery ? feePerKm : null,
  };
}

/// A seller or craftsman profile as its owner sees it (backend `SellerProfileOut` /
/// `CraftsmanProfileOut`), with what the application needs.
@immutable
class ProviderProfile {
  const ProviderProfile({
    required this.kind,
    required this.id,
    required this.status,
    required this.name,
    this.location,
    this.address,
    this.city,
    this.delivery = const DeliverySettings(),
    this.submittedAt,
    this.rejectionReason,
    this.suspendedReason,
    this.missing = const [],
    this.bio,
    this.yearsExperience,
    this.skillIds = const [],
  });

  factory ProviderProfile.fromJson(ProfileKind kind, Json json) => ProviderProfile(
    kind: kind,
    id: json['id'] as int,
    status: ProfileStatus.parse(json['status'] as String?),
    name: (kind == ProfileKind.seller ? json['business_name'] : json['display_name']) as String,
    location: GeoPin.fromJson(json['location']),
    address: json['address_text'] as String?,
    city: json['city'] as String?,
    delivery: DeliverySettings.fromJson(json),
    submittedAt: DateTime.tryParse(json['submitted_at'] as String? ?? ''),
    rejectionReason: json['rejection_reason'] as String?,
    suspendedReason: json['suspended_reason'] as String?,
    missing: List<String>.from(json['missing_for_approval'] as List? ?? const []),
    bio: json['bio'] as String?,
    yearsExperience: json['years_experience'] as int?,
    skillIds: List<int>.from(json['skill_category_ids'] as List? ?? const []),
  );

  final ProfileKind kind;
  final int id;
  final ProfileStatus status;

  /// The business name (seller) or the name buyers see (craftsman).
  final String name;
  final GeoPin? location;
  final String? address;
  final String? city;
  final DeliverySettings delivery;
  final DateTime? submittedAt;
  final String? rejectionReason;
  final String? suspendedReason;

  /// What still blocks submitting: `location`, `skills`, `portfolio_item_with_photo`.
  final List<String> missing;

  // Craftsman only.
  final String? bio;
  final int? yearsExperience;
  final List<int> skillIds;

  /// May be edited and sent for review (again).
  bool get canSubmit => status == ProfileStatus.draft || status == ProfileStatus.rejected;
}

/// Everything the application and status screens start from.
@immutable
class ApplicationSeed {
  const ApplicationSeed({
    required this.capabilities,
    this.profiles = const {},
    this.hasWorkPhotos = false,
  });

  final Capabilities capabilities;
  final Map<ProfileKind, ProviderProfile> profiles;

  /// The craftsman already has a portfolio project with a photo, which approval needs.
  final bool hasWorkPhotos;

  /// The roles that may be applied for: never applied, a draft, or not approved.
  bool canApply(ProfileKind kind) {
    final status = capabilities.of(kind).status;
    return status == ProfileStatus.none ||
        status == ProfileStatus.draft ||
        status == ProfileStatus.rejected;
  }

  List<ProfileKind> get applicable => [
    for (final k in ProfileKind.values)
      if (canApply(k)) k,
  ];
}
