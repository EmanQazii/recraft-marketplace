import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/widgets/navigation/app_navigation_bar.dart';
import '../application/badges_provider.dart';
import '../domain/app_tab.dart';
import 'widgets/tab_switcher.dart';

/// The signed-in frame: the current tab above the bottom navigation. Tapping the current
/// tab again returns it to its first screen.
class AppShell extends ConsumerWidget {
  const AppShell({super.key, required this.shell, required this.children});

  final StatefulNavigationShell shell;

  /// One navigator per tab, in [AppTab] order (from the router's container builder).
  final List<Widget> children;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final badges = ref.watch(badgesProvider);
    return Scaffold(
      body: TabSwitcher(index: shell.currentIndex, children: children),
      bottomNavigationBar: AppNavigationBar(
        selectedIndex: shell.currentIndex,
        onSelected: (i) => shell.goBranch(i, initialLocation: i == shell.currentIndex),
        destinations: [
          for (final tab in AppTab.values)
            NavDestination(
              label: tab.label,
              icon: tab.icon,
              badge: tab == AppTab.chat ? badges.chat : 0,
            ),
        ],
      ),
    );
  }
}
