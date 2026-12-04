import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_exception.dart';
import '../../../core/network/network_providers.dart';
import '../data/auth_repository.dart';
import '../data/auth_user.dart';

/// Who is signed in: the [AuthUser], or null when signed out. Restored from stored tokens on
/// launch; screens call [signIn], [signUp] and [signOut].
///
/// Failed sign-in attempts throw [ApiException] to the caller and leave the state alone, so
/// the form can show the error.
final sessionProvider = AsyncNotifierProvider<SessionController, AuthUser?>(
  SessionController.new,
);

class SessionController extends AsyncNotifier<AuthUser?> {
  AuthRepository get _repository => ref.read(authRepositoryProvider);

  @override
  Future<AuthUser?> build() async {
    // The refresh token stopped working: the session is over.
    ref.listen(sessionExpiredProvider, (_, _) => state = const AsyncData(null));
    try {
      return await _repository.currentUser();
    } on ApiException catch (error) {
      // Offline at launch: start signed out but keep the tokens for the next attempt.
      if (error.isNetwork) return null;
      rethrow;
    }
  }

  Future<AuthUser> signIn({required String email, required String password}) async {
    final user = await _repository.login(email: email, password: password);
    state = AsyncData(user);
    return user;
  }

  Future<AuthUser> signUp(RegisterRequest request) async {
    final user = await _repository.register(request);
    state = AsyncData(user);
    return user;
  }

  Future<void> signOut() async {
    await _repository.logout();
    state = const AsyncData(null);
  }
}
