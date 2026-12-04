import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/core/widgets/selection/selection_mark.dart';
import 'package:recraft/features/auth/auth_strings.dart';
import 'package:recraft/features/onboarding/onboarding_strings.dart';

import '../support/test_app.dart';

Future<void> _openLogin(WidgetTester tester, TestApp app) async {
  await launch(tester, app);
  await tapText(tester, AppStrings.logIn);
}

Future<void> _openSignUp(WidgetTester tester, TestApp app) async {
  await launch(tester, app);
  await tapText(tester, AppStrings.getStarted);
}

void main() {
  group('log in', () {
    testWidgets('empty submit shows field errors and sends nothing', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openLogin(tester, app);

      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.logIn));
      expect(find.text('Enter your email address.'), findsOneWidget);
      expect(find.text(AuthStrings.enterPassword), findsOneWidget);
      expect(app.backend.requests, isEmpty);
    });

    testWidgets('wrong password shows the backend message', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openLogin(tester, app);

      await fill(tester, AuthStrings.email, 'amina@example.com');
      await fill(tester, AuthStrings.password, 'nope');
      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.logIn));

      expect(find.text('Email or password is incorrect.'), findsOneWidget);
      expect(await app.tokens.read(), isNull);
    });

    testWidgets('success stores tokens and starts onboarding', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openLogin(tester, app);

      await fill(tester, AuthStrings.email, 'amina@example.com');
      await fill(tester, AuthStrings.password, goodPassword);
      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.logIn));

      expect((await app.tokens.read())?.refreshToken, 'r1');
      expect(find.text(OnboardingStrings.discoverTitle), findsOneWidget);
    });

    testWidgets('forgot password explains recovery in a sheet', (tester) async {
      useScreen(tester, phone);
      await _openLogin(tester, await TestApp.create());

      await tapText(tester, AuthStrings.forgotPassword);
      expect(find.text(AuthStrings.forgotTitle), findsOneWidget);
    });
  });

  group('sign up', () {
    testWidgets('requires terms, valid phone and a strong password', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openSignUp(tester, app);

      await fill(tester, AuthStrings.fullName, 'Amina Khan');
      await fill(tester, AuthStrings.email, 'amina@example.com');
      await fill(tester, AuthStrings.phone, '123');
      await fill(tester, AuthStrings.password, 'short');
      await fill(tester, AuthStrings.confirmPassword, 'short');
      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.createAccount));

      expect(find.text('Use 10 to 15 digits, e.g. 03001234567.'), findsOneWidget);
      expect(find.text('Your password needs everything listed below.'), findsOneWidget);
      expect(find.text(AuthStrings.agreeRequired), findsOneWidget);
      expect(app.backend.requests, isEmpty);
    });

    testWidgets('a taken email is shown under the email field', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openSignUp(tester, app);

      await _fillValidForm(tester, email: 'taken@example.com');
      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.createAccount));

      expect(find.text('An account with this email already exists.'), findsOneWidget);
      expect(app.backend.requests.single.data, containsPair('phone', '03001234567'));
    });

    testWidgets('success opens onboarding', (tester) async {
      useScreen(tester, phone);
      final app = await TestApp.create();
      await _openSignUp(tester, app);

      await _fillValidForm(tester);
      await tapOn(tester, find.widgetWithText(FilledButton, AuthStrings.createAccount));

      expect(find.text(OnboardingStrings.discoverTitle), findsOneWidget);
    });

    testWidgets('fits a small phone without overflow', (tester) async {
      useScreen(tester, const Size(320, 568));
      await _openSignUp(tester, await TestApp.create());
      expect(tester.takeException(), isNull);
    });
  });
}

Future<void> _fillValidForm(WidgetTester tester, {String email = 'amina@example.com'}) async {
  await fill(tester, AuthStrings.fullName, 'Amina Khan');
  await fill(tester, AuthStrings.email, email);
  await fill(tester, AuthStrings.phone, '0300 1234567');
  await fill(tester, AuthStrings.password, goodPassword);
  await fill(tester, AuthStrings.confirmPassword, goodPassword);
  await tapOn(tester, find.byType(SelectionMark));
}
