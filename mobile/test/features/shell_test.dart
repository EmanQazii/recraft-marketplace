import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/core/widgets/feedback/count_badge.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/plan/plan_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/test_app.dart';

Future<TestApp> _openStudio(WidgetTester tester) async {
  useScreen(tester, phone);
  final app = await TestApp.create(signedIn: true, stored: onboarded('sellSurplus'));
  await launch(tester, app);
  return app;
}

void main() {
  testWidgets('tabs switch and keep the bar; chat shows its unread badge', (tester) async {
    useScreen(tester, phone);
    await launch(tester, await TestApp.create(signedIn: true, stored: onboarded('findMaterials')));

    expect(find.text('Material Categories'), findsOneWidget);
    Finder badge(int count) => find.byWidgetPredicate((w) => w is CountBadge && w.count == count);
    expect(badge(3), findsOneWidget, reason: 'unread chat messages on the Chat tab');
    expect(badge(5), findsOneWidget, reason: 'unread notifications on the bell');

    // hitTestable: hidden tabs stay in the tree, so check what is actually on top.
    Finder visible(String text) => find.text(text).hitTestable();
    await tapText(tester, ShellStrings.plan);
    expect(visible(PlanStrings.startTitle), findsOneWidget);
    expect(visible('Material Categories'), findsNothing);
    await tapText(tester, ShellStrings.studio);
    expect(visible(AccountStrings.buyerProfile), findsOneWidget);
    await tapText(tester, ShellStrings.explore);
    expect(visible('Material Categories'), findsOneWidget);
    expect(visible(AccountStrings.buyerProfile), findsNothing);
  });

  testWidgets('studio shows each workspace by its application status', (tester) async {
    await _openStudio(tester);

    expect(find.text('Become a Seller'), findsOneWidget);
    expect(find.text('Under review'), findsOneWidget);
    expect(find.text('Your craftsman profile is waiting for admin approval.'), findsOneWidget);
    expect(find.text(AccountStrings.applicationStatus), findsOneWidget);
  });

  testWidgets('profile & settings shows details and logs out after confirming', (tester) async {
    final app = await _openStudio(tester);

    await tapText(tester, AccountStrings.profileAndSettings);
    expect(find.text('amina@example.com'), findsOneWidget);

    await tapText(tester, AccountStrings.personalInformation);
    expect(find.text('03001234567'), findsOneWidget);
    await tester.tapAt(const Offset(200, 40));
    await play(tester);

    // The list builds lazily, so bring the button into the built range first.
    await tester.scrollUntilVisible(
      find.text(AccountStrings.logOut),
      200,
      scrollable: pageScrollable,
    );
    await tapText(tester, AccountStrings.logOut);
    expect(find.text(AccountStrings.logOutTitle), findsOneWidget);
    await tapText(tester, AccountStrings.stayLoggedIn);
    expect(await app.tokens.read(), isNotNull);

    await tapText(tester, AccountStrings.logOut);
    await tapOn(tester, find.widgetWithText(FilledButton, AccountStrings.logOut));
    await play(tester, const Duration(seconds: 2));
    expect(find.text(AppStrings.welcomeHeadline), findsOneWidget);
    expect(await app.tokens.read(), isNull);
  });

  testWidgets('studio and settings fit a small phone', (tester) async {
    useScreen(tester, const Size(320, 568));
    await launch(tester, await TestApp.create(signedIn: true, stored: onboarded('sellSurplus')));
    expect(tester.takeException(), isNull);
    await tapText(tester, AccountStrings.profileAndSettings);
    expect(tester.takeException(), isNull);
  });
}
