/// Route paths. Navigate with these constants, never string literals.
abstract final class AppRoutes {
  static const splash = '/';
  static const welcome = '/welcome';
  static const login = '/login';
  static const register = '/register';

  static const onboarding = '/onboarding';
  static const onboardingInterests = '/onboarding/interests';
  static const onboardingFocus = '/onboarding/focus';

  /// Resolves to the user's starting tab (see `AppTab.startFor`).
  static const home = '/home';

  // The five tabs of the shell.
  static const explore = '/explore';
  static const plan = '/plan';
  static const activity = '/activity';
  static const chat = '/chat';
  static const studio = '/studio';

  /// Profile & Settings, above the shell.
  static const account = '/account';

  /// Open to signed-out users. Every other route except the splash needs a session.
  static const public = {welcome, login, register};

  /// Needs a session and finished onboarding.
  static bool isInApp(String location) =>
      location == home ||
      location == account ||
      [explore, plan, activity, chat, studio].any(location.startsWith);
}
