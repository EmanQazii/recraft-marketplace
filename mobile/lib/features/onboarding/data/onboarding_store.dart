import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/storage/preferences_provider.dart';
import '../domain/interest.dart';

/// Keeps each user's onboarding answers on this device.
///
/// The backend preferences (`PUT /me/preferences`) describe tastes (styles, colours, budget),
/// not reasons for using the app, so interests stay local and only personalise the UI.
class OnboardingStore {
  OnboardingStore(this._prefs);

  final SharedPreferences _prefs;

  String _key(int userId, String field) => 'onboarding.$userId.$field';

  bool isComplete(int userId) => _prefs.getBool(_key(userId, 'complete')) ?? false;

  OnboardingAnswers? read(int userId) {
    final interests = (_prefs.getStringList(_key(userId, 'interests')) ?? const [])
        .map(Interest.byName)
        .whereType<Interest>()
        .toSet();
    final focus = Interest.byName(_prefs.getString(_key(userId, 'focus')));
    if (interests.isEmpty || focus == null) return null;
    return OnboardingAnswers(interests: interests, focus: focus);
  }

  Future<void> save(int userId, OnboardingAnswers answers) async {
    await _prefs.setStringList(
      _key(userId, 'interests'),
      [for (final i in answers.interests) i.name],
    );
    await _prefs.setString(_key(userId, 'focus'), answers.focus.name);
    await _prefs.setBool(_key(userId, 'complete'), true);
  }
}

final onboardingStoreProvider = Provider<OnboardingStore>(
  (ref) => OnboardingStore(ref.watch(sharedPreferencesProvider)),
);
