import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/app/app.dart';
import 'package:recraft/core/config/app_config.dart';
import 'package:recraft/core/network/network_providers.dart';
import 'package:recraft/core/network/token_storage.dart';
import 'package:recraft/core/storage/preferences_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'explore_fixtures.dart';
import 'fake_backend.dart';
import 'plan_fixtures.dart';

const splashTime = Duration(milliseconds: 500);

/// The Figma frame size.
const phone = Size(393, 852);

const testUser = {
  'id': 7,
  'email': 'amina@example.com',
  'full_name': 'Amina Khan',
  'phone': '03001234567',
  'is_admin': false,
};

const goodPassword = 'Craft-2024';

/// Not a seller yet; craftsman application waiting for review.
const testCapabilities = {
  'is_admin': false,
  'seller': {'profile_id': null, 'status': null, 'active': false},
  'craftsman': {'profile_id': 4, 'status': 'pending', 'active': false},
  'features': {
    'list_material': {'allowed': false, 'reason': 'Activate a seller profile to unlock this.'},
    'manage_craft': {
      'allowed': false,
      'reason': 'Your craftsman profile is waiting for admin approval.',
    },
  },
  'activity_chips': ['buying'],
  'studio_chips': <String>[],
};

/// Preferences of a user who finished onboarding with [focus].
Map<String, Object> onboarded(String focus) => {
  'onboarding.7.complete': true,
  'onboarding.7.interests': [focus],
  'onboarding.7.focus': focus,
};

Map<String, Object?> authBody() => {
  'user': testUser,
  'tokens': {'access_token': 'a1', 'refresh_token': 'r1', 'expires_in': 900},
};

/// A small stand-in for the API: /auth/login, /auth/register, /me and /auth/logout.
(int, Object?) defaultApi(RequestOptions r) {
  final body = r.data is Map ? r.data as Map : const {};
  return switch ((r.method, r.path)) {
    ('POST', '/auth/login') =>
      body['password'] == goodPassword
          ? (200, authBody())
          : (401, apiError('INVALID_CREDENTIALS', 'Email or password is incorrect.')),
    ('POST', '/auth/register') =>
      body['email'] == 'taken@example.com'
          ? (409, apiError('EMAIL_TAKEN', 'An account with this email already exists.'))
          : (201, authBody()),
    ('GET', '/me') => (200, testUser),
    ('GET', '/me/capabilities') => (200, testCapabilities),
    ('GET', '/conversations/unread-count') => (200, {'total': 3, 'conversations': 2}),
    ('GET', '/notifications/unread-counts') => (200, {'total': 5, 'chips': <String, int>{}}),
    ('POST', '/auth/logout') => (204, null),
    ('GET', '/material-types') => (200, materialTypes),
    ('GET', '/products/categories') => (200, categories),
    ('GET', '/template-categories') => (200, categories),
    ('GET', '/listings') => (
      200,
      page([listingCard(1, 'Fir Wood Offcuts'), listingCard(2, 'Reclaimed Timber')], total: 2),
    ),
    ('GET', '/products') => (200, page([productCard(1, 'Reclaimed Wood Bench')])),
    ('GET', '/craftsmen') => (200, page([craftsmanCard(9, 'Ustad Rafiq')])),
    ('GET', '/listings/1') => (200, listingDetail(1)),
    ('GET', '/listings/2') => (200, {...listingDetail(2), 'title': 'Reclaimed Timber'}),
    ('GET', '/saved/ids') => (
      200,
      {'listing': <int>[], 'template': <int>[], 'product': <int>[], 'craftsman': <int>[]},
    ),
    ('GET', '/delivery/estimate') => (200, deliveryEstimate),
    ('GET', '/me/preferences') => (200, buyerPreferences),
    ('PUT', '/me/preferences') => (200, body),
    ('POST', '/orders') =>
      body['listing_id'] == 2
          ? (409, apiError('OPEN_ORDER_EXISTS', 'You already have an open order for this item.'))
          : (
              201,
              {
                'group_id': 1,
                'plan_id': null,
                'orders': [order(501, quantity: body['quantity'] as int)],
                'total': 0,
              },
            ),
    ('GET', '/orders') => (200, page([order(501)])),
    ('GET', '/orders/501') => (200, order(501)),
    ('POST', '/orders/501/cancel') => (200, order(501, status: 'cancelled', actions: [])),
    ('GET', '/plans') => (200, page([savedPlanCard(31)])),
    ('GET', '/plans/31') => (200, savedPlan(31)),
    ('POST', '/plans/preview') => (
      200,
      planResult(params: (body['params'] as Map).cast(), quantity: body['quantity'] as int? ?? 1),
    ),
    ('POST', '/plans') => (
      201,
      savedPlan(
        32,
        params: (body['params'] as Map).cast(),
        quantity: body['quantity'] as int? ?? 1,
      ),
    ),
    ('GET', '/projects/for-me') => (
      200,
      forMePage([projectCard(1, benchSlug, 'Reclaimed Wood Bench', verdict: 'feasible')]),
    ),
    ('GET', '/projects') => (
      200,
      page([
        projectCard(2, 'teak-shelf', 'Teak Wall Shelf', difficulty: 'easy', hours: 1.5),
        projectCard(3, 'planter-box', 'Offcut Planter Box', difficulty: 'easy', hours: 2),
      ]),
    ),
    ('GET', '/projects/$benchSlug') => (200, projectDetail()),
    ('POST', '/requests') => (201, quoteRequest(77, quoted: false)),
    ('GET', '/requests/77') => (200, quoteRequest(77)),
    ('POST', '/requests/77/cancel') => (200, quoteRequest(77, status: 'cancelled')),
    ('POST', '/quotes/601/accept') => (
      200,
      {
        'job': {'id': 88},
        'request': quoteRequest(77, status: 'accepted'),
      },
    ),
    ('GET', '/reviews/to-write') => (200, <Object>[]),
    ('GET', final path) when path.endsWith('/reviews') => (
      200,
      {
        'items': <Object>[],
        'total': 0,
        'limit': 20,
        'offset': 0,
        'summary': {'rating_avg': null, 'rating_count': 0},
      },
    ),
    ('POST', final path) when path.startsWith('/saved/') => (201, null),
    ('DELETE', final path) when path.startsWith('/saved/') => (204, null),
    _ => (404, apiError('NOT_FOUND')),
  };
}

class TestApp {
  TestApp._(this.widget, this.backend, this.tokens, this.preferences);

  final Widget widget;
  final FakeBackend backend;
  final MemoryTokenStorage tokens;
  final SharedPreferences preferences;

  static Future<TestApp> create({
    bool signedIn = false,
    Map<String, Object> stored = const {},
    (int, Object?) Function(RequestOptions)? api,
    List<Override> overrides = const [],
  }) async {
    SharedPreferences.setMockInitialValues(stored);
    final preferences = await SharedPreferences.getInstance();
    final tokens = MemoryTokenStorage();
    if (signedIn) {
      await tokens.write(const AuthTokens(accessToken: 'a1', refreshToken: 'r1'));
    }
    final backend = FakeBackend(api ?? defaultApi);
    final dio = Dio(BaseOptions(baseUrl: 'http://api.test'))..httpClientAdapter = backend;
    final widget = ProviderScope(
      overrides: [
        appConfigProvider.overrideWithValue(
          const AppConfig(
            apiBaseUrl: 'http://api.test',
            environment: 'test',
            splashMinimum: splashTime,
          ),
        ),
        tokenStorageProvider.overrideWithValue(tokens),
        sharedPreferencesProvider.overrideWithValue(preferences),
        dioProvider.overrideWithValue(dio),
        ...overrides,
      ],
      child: const RecraftApp(),
    );
    return TestApp._(widget, backend, tokens, preferences);
  }
}

/// Sets the test screen size in logical pixels.
void useScreen(WidgetTester tester, Size size) {
  tester.view.physicalSize = size * 3;
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
}

/// Runs frames for [duration]. pumpAndSettle cannot be used: illustrations sway forever.
Future<void> play(WidgetTester tester, [Duration duration = const Duration(seconds: 1)]) async {
  const frame = Duration(milliseconds: 16);
  for (var t = Duration.zero; t < duration; t += frame) {
    await tester.pump(frame);
  }
}

/// Starts the app and lets the splash finish.
Future<void> launch(WidgetTester tester, TestApp app) async {
  await tester.pumpWidget(app.widget);
  await play(tester, splashTime + const Duration(seconds: 3));
}

/// The innermost vertical scroll view: the page itself, not a text field's own horizontal
/// scroller or a carousel.
Finder get pageScrollable => find
    .byWidgetPredicate(
      (w) => w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical,
    )
    .last;

/// Scrolls [finder] into view, taps it and lets transitions finish.
Future<void> tapOn(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pump();
  await tester.tap(finder);
  await play(tester);
}

Future<void> tapText(WidgetTester tester, String text) => tapOn(tester, find.text(text).last);

/// Types into the field labelled [label].
Future<void> fill(WidgetTester tester, String label, String value) async {
  final field = find.descendant(
    of: find.ancestor(of: find.text(label), matching: find.byType(Column)).first,
    matching: find.byType(EditableText),
  );
  await tester.ensureVisible(field);
  await tester.enterText(field, value);
  // Focusing the field scrolls it into view; the page takes taps again once that settles.
  await play(tester, const Duration(milliseconds: 300));
}
