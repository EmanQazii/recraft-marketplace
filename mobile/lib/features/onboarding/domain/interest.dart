/// What a user wants from ReCraft (Figma "Onboarding 4 · Choose your interests").
///
/// Interests only personalise the app. They never grant the Seller or Craftsman
/// capabilities; those come from an approved provider application.
enum Interest {
  findMaterials('Find Materials', 'Discover surplus wood, tiles, marble and more.'),
  finishedProducts(
    'Explore Finished Products',
    'Find ready-made products created by skilled makers.',
  ),
  hireCraftsman('Hire a Craftsman', 'Find skilled people to build or customize your ideas.'),
  sellSurplus('Sell Surplus Materials', 'List leftover materials from your shop or business.'),
  offerServices('Offer Craftsmanship Services', 'Showcase your skills and offer your services.');

  const Interest(this.title, this.description);

  final String title;
  final String description;

  /// Needs an approved provider application before it can be used.
  bool get needsProviderApplication => this == sellSurplus || this == offerServices;

  static Interest? byName(String? name) {
    for (final interest in values) {
      if (interest.name == name) return interest;
    }
    return null;
  }
}

/// The finished onboarding choices.
class OnboardingAnswers {
  const OnboardingAnswers({required this.interests, required this.focus});

  final Set<Interest> interests;

  /// The main reason for using ReCraft; always one of [interests].
  final Interest focus;
}
