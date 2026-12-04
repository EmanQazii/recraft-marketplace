/// Copy for Figma "ReCraft · Onboarding 1–5".
abstract final class OnboardingStrings {
  static const skip = 'Skip';
  static const getStarted = 'Get Started';

  static const discoverTitle = 'Find materials worth giving a second life.';
  static const discoverBody =
      'Explore surplus materials and discover unique finished products that inspire new '
      'possibilities.';
  static const planTitle = 'Turn materials into possibilities.';
  static const planBody =
      'Discover creative project ideas based on available materials, your preferences and '
      'your budget.';
  static const createTitle = 'Bring your ideas to life.';
  static const createBody =
      'Build something yourself or collaborate with skilled craftsmen to turn your ideas into '
      'reality.';

  static const interestsTitle = 'What brings you to ReCraft?';
  static const interestsBody =
      "Select everything you're interested in. We'll personalize your experience around your "
      'needs.';
  static const selectAtLeastOne = 'Select at least one option.';
  static String selectedCount(int n) => n == 1 ? '1 interest selected' : '$n interests selected';

  static const focusTitle = 'What matters most to you?';
  static const focusBody =
      "Choose your main reason for using ReCraft. We'll use this to personalize your starting "
      'experience.';
  static const focusEmptyTitle = 'Your chosen interests will appear here.';
  static const focusEmptyBody = 'Go back and select at least one interest.';
  static const focusNote =
      'Your other interests will remain accessible. You can update your preferences later.';
  static const providerNote =
      'Selling materials and offering services need a short provider application. You can '
      'start it from your profile once you are in.';
  static const finishSetup = 'Finish Setup';
}
