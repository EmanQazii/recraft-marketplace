import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/onboarding_store.dart';
import '../domain/interest.dart';

/// Choices made so far on the interests and focus screens.
@immutable
class OnboardingDraft {
  const OnboardingDraft({this.interests = const {}, this.focus});

  /// In the order shown on screen.
  final Set<Interest> interests;
  final Interest? focus;

  bool get canContinue => interests.isNotEmpty;
  bool get canFinish => focus != null && interests.contains(focus);

  /// Selected interests in display order.
  List<Interest> get ordered => [
    for (final interest in Interest.values)
      if (interests.contains(interest)) interest,
  ];
}

final onboardingProvider = NotifierProvider<OnboardingController, OnboardingDraft>(
  OnboardingController.new,
);

class OnboardingController extends Notifier<OnboardingDraft> {
  @override
  OnboardingDraft build() => const OnboardingDraft();

  void toggle(Interest interest) {
    final interests = {...state.interests};
    if (!interests.remove(interest)) interests.add(interest);
    var focus = state.focus;
    if (!interests.contains(focus)) focus = null;
    // With a single interest the answer to "what matters most" is already known.
    if (interests.length == 1) focus = interests.first;
    state = OnboardingDraft(interests: interests, focus: focus);
  }

  void chooseFocus(Interest interest) {
    state = OnboardingDraft(interests: state.interests, focus: interest);
  }

  /// Saves the answers for the signed-in user.
  Future<void> finish() async {
    final user = ref.read(sessionProvider).value;
    final focus = state.focus;
    if (user == null || focus == null) return;
    await ref
        .read(onboardingStoreProvider)
        .save(user.id, OnboardingAnswers(interests: state.interests, focus: focus));
  }
}
