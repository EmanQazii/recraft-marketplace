import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/app/app.dart';
import 'package:recraft/core/config/app_config.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/core/network/network_providers.dart';
import 'package:recraft/core/network/token_storage.dart';

const _splash = Duration(milliseconds: 500);

Widget _app() => ProviderScope(
  overrides: [
    appConfigProvider.overrideWithValue(
      const AppConfig(
        apiBaseUrl: 'http://test.invalid/api/v1',
        environment: 'test',
        splashMinimum: _splash,
      ),
    ),
    tokenStorageProvider.overrideWithValue(MemoryTokenStorage()),
  ],
  child: const RecraftApp(),
);

/// Sets the test screen size in logical pixels.
void _useScreen(WidgetTester tester, Size size) {
  tester.view.physicalSize = size * 3;
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
}

/// The Figma frame size.
const _phone = Size(393, 852);

/// Runs frames for [duration]. pumpAndSettle cannot be used: the welcome plant sways forever.
Future<void> _play(WidgetTester tester, Duration duration) async {
  const frame = Duration(milliseconds: 16);
  for (var t = Duration.zero; t < duration; t += frame) {
    await tester.pump(frame);
  }
}

/// Starts the app and waits until the welcome screen has fully animated in.
Future<void> _openWelcome(WidgetTester tester) async {
  await tester.pumpWidget(_app());
  await _play(tester, _splash + const Duration(seconds: 3));
}

/// Scrolls [text] into view, taps it and lets the route transition finish.
Future<void> _tap(WidgetTester tester, String text) async {
  await tester.ensureVisible(find.text(text));
  await tester.tap(find.text(text));
  await _play(tester, const Duration(seconds: 1));
}

void main() {
  testWidgets('splash leads to the welcome screen', (tester) async {
    _useScreen(tester, _phone);
    await tester.pumpWidget(_app());
    expect(find.text(AppStrings.splashTagline), findsOneWidget);

    await _play(tester, _splash + const Duration(seconds: 3));
    expect(find.text(AppStrings.splashTagline), findsNothing);
    expect(find.text(AppStrings.welcomeHeadline), findsOneWidget);
    expect(find.text(AppStrings.getStarted), findsOneWidget);
    expect(find.text(AppStrings.logIn), findsOneWidget);
  });

  testWidgets('Log In and Get Started open their screens', (tester) async {
    _useScreen(tester, _phone);
    await _openWelcome(tester);

    await _tap(tester, AppStrings.logIn);
    expect(find.text('Log in'), findsOneWidget);

    await tester.pageBack();
    await _play(tester, const Duration(seconds: 1));
    await _tap(tester, AppStrings.getStarted);
    expect(find.text('Create account'), findsOneWidget);
  });

  testWidgets('welcome fits a small phone without overflow', (tester) async {
    _useScreen(tester, const Size(320, 568));
    await _openWelcome(tester);
    expect(tester.takeException(), isNull);
    expect(find.text(AppStrings.welcomeHeadline), findsOneWidget);
  });

  testWidgets('welcome stays centred and narrow on a tablet', (tester) async {
    _useScreen(tester, const Size(820, 1180));
    await _openWelcome(tester);
    expect(tester.takeException(), isNull);
    expect(tester.getSize(find.byType(FilledButton)).width, lessThanOrEqualTo(440));
  });
}
