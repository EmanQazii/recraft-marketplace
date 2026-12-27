import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:recraft/app/router/tab_return.dart';
import 'package:recraft/features/shell/domain/app_tab.dart';

/// A shell with every tab, and two pages pushed above it like Selected Items and the
/// request confirmation. The confirmation leaves with PopScope + returnToTab, as the real one.
GoRouter _router() => GoRouter(
  initialLocation: AppTab.explore.path,
  routes: [
    StatefulShellRoute.indexedStack(
      builder: (context, state, shell) => shell,
      branches: [
        for (final tab in AppTab.values)
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: tab.path,
                builder: (context, state) => Scaffold(body: Text('tab ${tab.name}')),
              ),
            ],
          ),
      ],
    ),
    GoRoute(
      path: '/items',
      builder: (context, state) => const Scaffold(body: Text('items')),
    ),
    GoRoute(
      path: '/done',
      builder: (context, state) => PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) context.returnToTab();
        },
        child: Scaffold(
          body: Builder(builder: (context) => Text('done from ${context.underlyingTab.name}')),
        ),
      ),
    ),
    GoRoute(
      path: '/order',
      builder: (context, state) => const Scaffold(body: Text('order')),
    ),
  ],
);

Future<GoRouter> _pumpFlowFrom(WidgetTester tester, AppTab start) async {
  final router = _router();
  await tester.pumpWidget(MaterialApp.router(routerConfig: router));
  router.go(start.path);
  await tester.pumpAndSettle();
  unawaited(router.push('/items'));
  await tester.pumpAndSettle();
  unawaited(router.push('/done'));
  await tester.pumpAndSettle();
  return router;
}

void main() {
  testWidgets('the tab under a flow started in Plan is Plan', (tester) async {
    await _pumpFlowFrom(tester, AppTab.plan);
    expect(find.text('done from plan'), findsOneWidget);
  });

  testWidgets('Back from the confirmation returns to the tab, not the pages below', (tester) async {
    final router = await _pumpFlowFrom(tester, AppTab.plan);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('tab plan'), findsOneWidget);
    expect(find.text('items'), findsNothing);
    expect(router.canPop(), isFalse);
  });

  testWidgets('a follow-up page opens above the tab, so Back from it lands on the tab', (
    tester,
  ) async {
    await _pumpFlowFrom(tester, AppTab.explore);
    tester.element(find.text('done from explore')).returnToTab(then: '/order');
    await tester.pumpAndSettle();
    expect(find.text('order'), findsOneWidget);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('tab explore'), findsOneWidget);
  });
}
