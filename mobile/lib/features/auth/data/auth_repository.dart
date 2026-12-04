import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../../core/network/token_storage.dart';
import 'auth_user.dart';

/// Talks to `/auth/*` and `/me`, and keeps the token pair in [TokenStorage].
class AuthRepository {
  AuthRepository(this._api, this._tokens);

  final ApiClient _api;
  final TokenStorage _tokens;

  Future<AuthUser> login({required String email, required String password}) {
    return _authenticate('/auth/login', {'email': email, 'password': password});
  }

  Future<AuthUser> register(RegisterRequest request) {
    return _authenticate('/auth/register', request.toJson());
  }

  /// The account behind the stored tokens, or null when there are none.
  Future<AuthUser?> currentUser() async {
    if (await _tokens.read() == null) return null;
    return _api.get('/me', decode: (json) => AuthUser.fromJson(json! as Map<String, dynamic>));
  }

  /// Revokes the refresh token on the server, then forgets the tokens here. The local sign
  /// out happens even when the server cannot be reached.
  Future<void> logout() async {
    final tokens = await _tokens.read();
    try {
      if (tokens != null) {
        await _api.post<void>(
          '/auth/logout',
          body: {'refresh_token': tokens.refreshToken},
          authenticated: false,
          decode: (_) {},
        );
      }
    } finally {
      await _tokens.clear();
    }
  }

  Future<AuthUser> _authenticate(String path, Map<String, Object> body) async {
    final (user, tokens) = await _api.post(
      path,
      body: body,
      authenticated: false,
      decode: (json) {
        final map = json! as Map<String, dynamic>;
        return (
          AuthUser.fromJson(map['user'] as Map<String, dynamic>),
          AuthTokens.fromJson(map['tokens'] as Map<String, dynamic>),
        );
      },
    );
    await _tokens.write(tokens);
    return user;
  }
}

final authRepositoryProvider = Provider<AuthRepository>(
  (ref) => AuthRepository(ref.watch(apiClientProvider), ref.watch(tokenStorageProvider)),
);
