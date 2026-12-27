import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

import '../../features/shell/domain/app_tab.dart';

/// Leaving a flow that was pushed above the tabs (Selected Items, a purchase request).
///
/// Pushed pages sit on top of the shell, and the shell still shows the tab the person left
/// to start the flow: Explore for a listing or product, Plan for a project's materials. That
/// tab is read from the router's match list, so nothing has to remember where a flow began.
extension TabReturn on BuildContext {
  /// The tab under the pushed pages; Explore if the shell is not in the stack.
  AppTab get underlyingTab {
    final matches = GoRouter.of(this).routerDelegate.currentConfiguration.matches;
    for (final match in matches) {
      if (match is ShellRouteMatch) {
        final location = match.matches.last.matchedLocation;
        for (final tab in AppTab.values) {
          if (tab.path == location) return tab;
        }
      }
    }
    return AppTab.explore;
  }

  /// Closes every pushed page and shows [underlyingTab], optionally opening [then] above it,
  /// so Back from that page lands on the tab instead of the finished flow.
  void returnToTab({String? then}) {
    final router = GoRouter.of(this);
    router.go(underlyingTab.path);
    if (then != null) router.push(then);
  }
}
