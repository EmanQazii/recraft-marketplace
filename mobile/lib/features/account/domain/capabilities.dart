import 'package:flutter/foundation.dart';

/// Where a seller or craftsman profile stands (backend `ProfileCapOut.status`).
enum ProfileStatus {
  /// Never applied.
  none,
  draft,
  pending,
  approved,
  rejected,
  suspended;

  static ProfileStatus parse(String? value) => switch (value) {
    'draft' => draft,
    'pending' => pending,
    'approved' => approved,
    'rejected' => rejected,
    'suspended' => suspended,
    _ => none,
  };
}

enum ProfileKind { seller, craftsman }

@immutable
class ProfileAccess {
  const ProfileAccess({required this.status, this.profileId, this.active = false});

  factory ProfileAccess.fromJson(Map<String, dynamic> json) => ProfileAccess(
    profileId: json['profile_id'] as int?,
    status: ProfileStatus.parse(json['status'] as String?),
    active: json['active'] as bool? ?? false,
  );

  final int? profileId;
  final ProfileStatus status;

  /// May start new work (approved).
  final bool active;

  /// May open the workspace: approved, or suspended to finish open work.
  bool get canOpenWorkspace =>
      status == ProfileStatus.approved || status == ProfileStatus.suspended;
}

/// A feature the user may or may not use, with the reason when locked.
@immutable
class FeatureAccess {
  const FeatureAccess({required this.allowed, this.reason});

  final bool allowed;
  final String? reason;
}

/// What the signed-in user may do (`GET /me/capabilities`). The server enforces the same
/// rules; the app uses this only to decide what to show.
@immutable
class Capabilities {
  const Capabilities({
    required this.isAdmin,
    required this.seller,
    required this.craftsman,
    this.features = const {},
    this.activityChips = const [],
    this.studioChips = const [],
  });

  factory Capabilities.fromJson(Map<String, dynamic> json) {
    final features = (json['features'] as Map<String, dynamic>? ?? const {}).map((key, value) {
      final f = value as Map<String, dynamic>;
      return MapEntry(
        key,
        FeatureAccess(allowed: f['allowed'] as bool? ?? false, reason: f['reason'] as String?),
      );
    });
    return Capabilities(
      isAdmin: json['is_admin'] as bool? ?? false,
      seller: ProfileAccess.fromJson(json['seller'] as Map<String, dynamic>),
      craftsman: ProfileAccess.fromJson(json['craftsman'] as Map<String, dynamic>),
      features: features,
      activityChips: List<String>.from(json['activity_chips'] as List? ?? const []),
      studioChips: List<String>.from(json['studio_chips'] as List? ?? const []),
    );
  }

  final bool isAdmin;
  final ProfileAccess seller;
  final ProfileAccess craftsman;
  final Map<String, FeatureAccess> features;
  final List<String> activityChips;
  final List<String> studioChips;

  ProfileAccess of(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => seller,
    ProfileKind.craftsman => craftsman,
  };

  /// Has an application in any state other than approved, so "Application Status" matters.
  bool get hasApplication => [
    seller,
    craftsman,
  ].any((p) => p.status != ProfileStatus.none && p.status != ProfileStatus.approved);
}
