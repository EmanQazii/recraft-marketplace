import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/network/network_providers.dart';
import '../../account/domain/capabilities.dart';
import '../../explore/domain/common.dart';
import '../domain/provider_profile.dart';

/// The provider application: `/sellers/me` and `/craftsmen/me` (create, update, submit),
/// and the craftsman's portfolio, which approval needs a photo in.
class ApplicationRepository {
  const ApplicationRepository(this._api);

  final ApiClient _api;

  static String _base(ProfileKind kind) =>
      kind == ProfileKind.seller ? '/sellers/me' : '/craftsmen/me';

  /// The user's own profile, or null if they never started one.
  Future<ProviderProfile?> profile(ProfileKind kind) async {
    try {
      return await _api.get(
        _base(kind),
        decode: (json) => ProviderProfile.fromJson(kind, json! as Json),
      );
    } on ApiException catch (e) {
      if (e.code == 'PROFILE_NOT_FOUND') return null;
      rethrow;
    }
  }

  /// Creates the profile as a draft, or updates the existing one.
  Future<ProviderProfile> save(ProfileKind kind, Json body, {required bool exists}) {
    ProviderProfile decode(Object? json) => ProviderProfile.fromJson(kind, json! as Json);
    return exists
        ? _api.put(_base(kind), body: body, decode: decode)
        : _api.post(_base(kind), body: body, decode: decode);
  }

  /// Moves the pickup or workshop point. The backend replaces the whole profile, so
  /// everything else is read first and sent back as it was. The status does not change.
  Future<ProviderProfile> move(
    ProfileKind kind, {
    required GeoPin pin,
    required String city,
    String? address,
  }) async {
    final current = await _api.get(_base(kind), decode: (json) => json! as Json);
    const delivery = [
      'offers_delivery',
      'delivery_radius_km',
      'delivery_base_fee',
      'delivery_fee_per_km',
    ];
    final own = switch (kind) {
      ProfileKind.seller => const ['business_name'],
      ProfileKind.craftsman => const [
        'display_name',
        'bio',
        'years_experience',
        'is_available',
        'skill_category_ids',
      ],
    };
    return save(kind, {
      for (final key in [...own, ...delivery]) key: current[key],
      'location': pin.toJson(),
      'city': city,
      'address_text': address,
    }, exists: true);
  }

  /// Sends the profile for admin review.
  Future<ProviderProfile> submit(ProfileKind kind) => _api.post(
    '${_base(kind)}/submit',
    decode: (json) => ProviderProfile.fromJson(kind, json! as Json),
  );

  /// Whether the portfolio has a project with a photo that was not rejected.
  Future<bool> hasWorkPhotos() => _api.get(
    '/craftsmen/me/portfolio',
    decode: (json) => (json! as List).cast<Json>().any(
      (i) => i['status'] != 'rejected' && (i['images'] as List? ?? const []).isNotEmpty,
    ),
  );

  /// Adds a "Previous work" project to the portfolio and returns its id.
  Future<int> addWorkProject({required String title, int? categoryId}) => _api.post(
    '/craftsmen/me/portfolio',
    body: {'title': title, 'category_id': categoryId},
    decode: (json) => (json! as Json)['id'] as int,
  );

  Future<void> addWorkPhoto(int projectId, String path) async => _api.post(
    '/craftsmen/me/portfolio/$projectId/images',
    body: FormData.fromMap({'file': await MultipartFile.fromFile(path)}),
    decode: (_) {},
  );
}

final applicationRepositoryProvider = Provider<ApplicationRepository>(
  (ref) => ApplicationRepository(ref.watch(apiClientProvider)),
);
