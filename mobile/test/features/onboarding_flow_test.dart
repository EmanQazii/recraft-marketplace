import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/onboarding/domain/interest.dart';
import 'package:recraft/features/onboarding/onboarding_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/test_app.dart';

void main() {
  testWidgets('a signed-in user who has not onboarded starts at the intro', (tester) async {
    useScreen(tester, phone);
    await launch(tester, await TestApp.create(signedIn: true));
    expect(find.text(OnboardingStrings.discoverTitle), findsOneWidget);
  });

  testWidgets('a returning user who finished onboarding goes straight home', (tester) async {
    useScreen(tester, phone);
    final app = await TestApp.create(signedIn: true, stored: onboarded('hireCraftsman'));
    await launch(tester, app);
    // Buyers start in Explore.
    expect(find.text(ShellStrings.exploreSoonTitle), findsOneWidget);
  });

  testWidgets('intro, interests and focus save the answers and open home', (tester) async {
    useScreen(tester, phone);
    final app = await TestApp.create(signedIn: true);
    await launch(tester, app);

    await tapText(tester, AppStrings.continueLabel);
    expect(find.text(OnboardingStrings.planTitle), findsOneWidget);
    await tapText(tester, AppStrings.continueLabel);
    await tapText(tester, OnboardingStrings.getStarted);

    // Continue is disabled until an interest is chosen.
    expect(find.text(OnboardingStrings.selectAtLeastOne), findsOneWidget);
    final continueButton = find.widgetWithText(FilledButton, AppStrings.continueLabel);
    expect(tester.widget<FilledButton>(continueButton).onPressed, isNull);

    await tapText(tester, Interest.findMaterials.title);
    await tapText(tester, Interest.sellSurplus.title);
    expect(find.text(OnboardingStrings.selectedCount(2)), findsOneWidget);
    await tapOn(tester, continueButton);

    // Only the chosen interests are offered, and selling needs an application.
    expect(find.text(Interest.hireCraftsman.title), findsNothing);
    expect(find.text(OnboardingStrings.providerNote), findsOneWidget);
    await tapText(tester, Interest.sellSurplus.title);
    await tapOn(tester, find.widgetWithText(FilledButton, OnboardingStrings.finishSetup));

    expect(app.preferences.getBool('onboarding.7.complete'), isTrue);
    expect(app.preferences.getString('onboarding.7.focus'), 'sellSurplus');
    // Sellers start in Studio.
    expect(find.text(AccountStrings.buyerProfile), findsOneWidget);
  });

  testWidgets('Skip jumps to the interests', (tester) async {
    useScreen(tester, phone);
    await launch(tester, await TestApp.create(signedIn: true));
    await tapText(tester, OnboardingStrings.skip);
    expect(find.text(OnboardingStrings.interestsTitle), findsOneWidget);
  });

  testWidgets('intro and interests fit a small phone', (tester) async {
    useScreen(tester, const Size(320, 568));
    await launch(tester, await TestApp.create(signedIn: true));
    expect(tester.takeException(), isNull);
    await tapText(tester, OnboardingStrings.skip);
    expect(tester.takeException(), isNull);
  });
}
