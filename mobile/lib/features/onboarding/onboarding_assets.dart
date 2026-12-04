/// Illustration layers of the onboarding screens, exported from Figma one file per layer so
/// each can animate on its own.
abstract final class OnboardingAssets {
  static const _root = 'assets/images/onboarding';

  static String discover(String layer) => '$_root/discover/$layer.svg';
  static String plan(String layer) => '$_root/plan/$layer.svg';
  static String create(String layer) => '$_root/create/$layer.svg';
  static String interest(String layer) => '$_root/interests/$layer.svg';
}
