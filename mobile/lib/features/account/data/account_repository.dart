import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../domain/capabilities.dart';

/// The signed-in user's account data beyond `/me`.
class AccountRepository {
  AccountRepository(this._api);

  final ApiClient _api;

  Future<Capabilities> capabilities() => _api.get(
    '/me/capabilities',
    decode: (json) => Capabilities.fromJson(json! as Map<String, dynamic>),
  );
}

final accountRepositoryProvider = Provider<AccountRepository>(
  (ref) => AccountRepository(ref.watch(apiClientProvider)),
);
