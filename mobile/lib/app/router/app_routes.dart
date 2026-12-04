/// Route paths. Navigate with these constants, never string literals.
abstract final class AppRoutes {
  static const splash = '/';
  static const welcome = '/welcome';
  static const login = '/login';
  static const register = '/register';

  static const onboarding = '/onboarding';
  static const onboardingInterests = '/onboarding/interests';
  static const onboardingFocus = '/onboarding/focus';

  static const home = '/home';

  /// Open to signed-out users. Every other route except the splash needs a session.
  static const public = {welcome, login, register};
}
