import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_assets.dart';
import '../../onboarding/domain/interest.dart';
import '../shell_strings.dart';

/// The five permanent destinations (Figma: "Single account; no role or mode switching").
enum AppTab {
  explore(ShellStrings.explore, AppAssets.navExplore, AppRoutes.explore),
  plan(ShellStrings.plan, AppAssets.navPlan, AppRoutes.plan),
  activity(ShellStrings.activity, AppAssets.navActivity, AppRoutes.activity),
  chat(ShellStrings.chat, AppAssets.navChat, AppRoutes.chat),
  studio(ShellStrings.studio, AppAssets.navStudio, AppRoutes.studio);

  const AppTab(this.label, this.icon, this.path);

  final String label;
  final String icon;
  final String path;

  /// Where a user lands after sign-in, from their onboarding focus: buyers start in
  /// Explore, people who want to sell or offer services start in Studio.
  static AppTab startFor(Interest? focus) => switch (focus) {
    Interest.sellSurplus || Interest.offerServices => studio,
    _ => explore,
  };
}
