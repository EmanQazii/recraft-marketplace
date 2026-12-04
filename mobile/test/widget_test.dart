import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/features/auth/auth_strings.dart';

import 'support/test_app.dart';

void main() {
  testWidgets('splash leads to the welcome screen', (tester) async {
    useScreen(tester, phone);
    final app = await TestApp.create();
    await tester.pumpWidget(app.widget);
    expect(find.text(AppStrings.splashTagline), findsOneWidget);

    await play(tester, splashTime + const Duration(seconds: 3));
    expect(find.text(AppStrings.splashTagline), findsNothing);
    expect(find.text(AppStrings.welcomeHeadline), findsOneWidget);
    expect(find.text(AppStrings.getStarted), findsOneWidget);
    expect(find.text(AppStrings.logIn), findsOneWidget);
  });

  testWidgets('Log In and Get Started open their screens', (tester) async {
    useScreen(tester, phone);
    await launch(tester, await TestApp.create());

    await tapText(tester, AppStrings.logIn);
    expect(find.text(AuthStrings.logInTitle), findsOneWidget);

    await tester.pageBack();
    await play(tester);
    await tapText(tester, AppStrings.getStarted);
    expect(find.text(AuthStrings.signUpTitle), findsOneWidget);
  });

  testWidgets('welcome fits a small phone without overflow', (tester) async {
    useScreen(tester, const Size(320, 568));
    await launch(tester, await TestApp.create());
    expect(tester.takeException(), isNull);
    expect(find.text(AppStrings.welcomeHeadline), findsOneWidget);
  });

  testWidgets('welcome stays centred and narrow on a tablet', (tester) async {
    useScreen(tester, const Size(820, 1180));
    await launch(tester, await TestApp.create());
    expect(tester.takeException(), isNull);
    expect(tester.getSize(find.byType(FilledButton)).width, lessThanOrEqualTo(440));
  });
}
