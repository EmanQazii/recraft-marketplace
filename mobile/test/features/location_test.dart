import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/location/geo_pin.dart';
import 'package:recraft/core/location/pakistan_cities.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/account/domain/capabilities.dart';
import 'package:recraft/features/apply/application/application_form.dart';
import 'package:recraft/features/apply/apply_strings.dart';
import 'package:recraft/features/apply/domain/provider_profile.dart';
import 'package:recraft/features/plan/plan_strings.dart';
import 'package:recraft/features/plan/presentation/plan_home_screen.dart';
import 'package:recraft/features/plan/presentation/widgets/project_cards.dart';
import 'package:recraft/features/purchasing/purchasing_strings.dart';
import 'package:recraft/features/seller/seller_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/apply_fixtures.dart';
import '../support/explore_fixtures.dart';
import '../support/plan_fixtures.dart';
import '../support/seller_fixtures.dart' show sellerCapabilities, sellerStats;
import '../support/test_app.dart';

const _lahore = {'lat': 31.5204, 'lng': 74.3587};

/// Remembers the saved location and prices plans with it, like the backend.
(int, Object?) Function(RequestOptions) _buyerApi() {
  Map<String, Object?> preferences = buyerPreferences;
  return (r) {
    final body = r.data is Map ? (r.data as Map).cast<String, Object?>() : null;
    switch ((r.method, r.path)) {
      case ('GET', '/me/preferences'):
        return (200, preferences);
      case ('PUT', '/me/preferences'):
        return (200, preferences = body!);
      case ('POST', '/plans/preview'):
        final pin = preferences['location'];
        return (
          200,
          {
            ...planResult(),
            'destination': {'kind': pin == null ? 'none' : 'saved_pin', 'pin': pin},
          },
        );
      default:
        return defaultApi(r);
    }
  };
}

/// An approved seller and craftsman whose profiles keep what is sent.
(int, Object?) Function(RequestOptions) _providerApi() {
  Map<String, Object?> seller = {
    ...sellerProfile(status: 'approved'),
    'address_text': 'Gulgasht',
    'offers_delivery': true,
    'delivery_radius_km': 15,
    'delivery_base_fee': 300,
    'delivery_fee_per_km': 25,
  };
  Map<String, Object?> craftsman = {...craftsmanProfile(status: 'approved'), 'is_available': false};
  return (r) => switch ((r.method, r.path)) {
    ('GET', '/me/capabilities') => (
      200,
      {
        ...sellerCapabilities,
        'craftsman': {'profile_id': 4, 'status': 'approved', 'active': true},
      },
    ),
    ('GET', '/me/stats') => (200, sellerStats),
    ('GET', '/sellers/me/listings') => (200, page([])),
    ('GET', '/sellers/me') => (200, seller),
    ('PUT', '/sellers/me') => (200, seller = {...seller, ...(r.data as Map).cast()}),
    ('GET', '/craftsmen/me') => (200, craftsman),
    ('PUT', '/craftsmen/me') => (200, craftsman = {...craftsman, ...(r.data as Map).cast()}),
    _ => defaultApi(r),
  };
}

Future<TestApp> _open(
  WidgetTester tester,
  (int, Object?) Function(RequestOptions) api, {
  Size size = phone,
}) async {
  useScreen(tester, size);
  final app = await TestApp.create(signedIn: true, stored: onboarded('findMaterials'), api: api);
  await launch(tester, app);
  return app;
}

Future<void> _openMatching(WidgetTester tester) async {
  await tapText(tester, ShellStrings.plan);
  await play(tester);
  await tester.scrollUntilVisible(
    find.text(PlanStrings.ideasForYou),
    200,
    scrollable: find
        .descendant(of: find.byType(PlanHomeScreen), matching: find.byType(Scrollable))
        .first,
  );
  await play(tester);
  await tapOn(tester, find.widgetWithText(ProjectIdeaCard, 'Reclaimed Wood Bench').first);
  await tapText(tester, PlanStrings.checkAvailability);
  await play(tester);
}

/// Picks [city] in the search sheet that is open.
Future<void> _pickCity(WidgetTester tester, String city) async {
  await tester.enterText(find.byType(EditableText).last, city);
  await play(tester);
  await tapOn(tester, find.text(city).last);
  await play(tester);
}

/// Tapping scrolls the button to the top edge; this goes back to where the page starts.
Future<void> _toTop(WidgetTester tester) async {
  await tester.drag(pageScrollable, const Offset(0, 700));
  await play(tester);
}

Future<void> _openSettings(WidgetTester tester) async {
  await tapText(tester, ShellStrings.studio);
  await play(tester);
  await tapText(tester, AccountStrings.profileAndSettings);
  await play(tester);
}

Iterable<RequestOptions> _calls(TestApp app, String method, String path) =>
    app.backend.requests.where((r) => r.method == method && r.path == path);

void main() {
  group('in a plan', () {
    testWidgets('a buyer with no location adds one on Material Matching', (tester) async {
      final app = await _open(tester, _buyerApi());
      await _openMatching(tester);

      expect(find.text(PlanStrings.addLocation).hitTestable(), findsOneWidget);
      expect(find.text(PurchasingStrings.useMyLocation).hitTestable(), findsOneWidget);
      expect(find.text(PlanStrings.noDestinationNote, skipOffstage: false), findsOneWidget);
      expect(_calls(app, 'POST', '/plans/preview'), hasLength(1));

      await tapText(tester, PurchasingStrings.chooseCity);
      await _pickCity(tester, 'Lahore');

      final saved = _calls(app, 'PUT', '/me/preferences').single.data as Map;
      expect(saved['location'], _lahore);
      expect(_calls(app, 'POST', '/plans/preview'), hasLength(2), reason: 'planned again');
      await _toTop(tester);
      expect(find.text(PlanStrings.deliverTo('Lahore')), findsOneWidget);
      expect(find.text(PlanStrings.addLocation), findsNothing);
      expect(find.text(PlanStrings.totalEstimateNote, skipOffstage: false), findsOneWidget);
    });

    testWidgets('changing it after the plan was saved saves the plan again', (tester) async {
      final app = await _open(tester, _buyerApi());
      await _openMatching(tester);
      await tapText(tester, PurchasingStrings.chooseCity);
      await _pickCity(tester, 'Lahore');
      await tapText(tester, PlanStrings.continueToOptions);
      await tester.pageBack();
      await play(tester);
      await _toTop(tester);

      await tapText(tester, PlanStrings.changeLocation);
      expect(find.text(PurchasingStrings.myLocation), findsOneWidget);
      await tapText(tester, PurchasingStrings.chooseCity);
      await _pickCity(tester, 'Multan');
      await tapText(tester, PurchasingStrings.done);
      await _toTop(tester);
      expect(find.text(PlanStrings.deliverTo('Multan')), findsOneWidget);

      await tapText(tester, PlanStrings.continueToOptions);
      expect(_calls(app, 'POST', '/plans'), hasLength(2));
    });

    testWidgets('a public job asks for the location before it is sent', (tester) async {
      final app = await _open(tester, _buyerApi());
      await _openMatching(tester);
      await tapText(tester, PlanStrings.continueToOptions);
      await play(tester);
      await tapText(tester, PlanStrings.postPublicJob);

      await tapText(tester, PlanStrings.postJob);
      await play(tester);
      expect(find.text(PlanStrings.jobLocationRequired), findsOneWidget);
      expect(_calls(app, 'POST', '/requests'), isEmpty);
      expect(find.text(PurchasingStrings.chooseCity).hitTestable(), findsOneWidget);

      await tapText(tester, PurchasingStrings.chooseCity);
      await _pickCity(tester, 'Lahore');
      expect(find.text(PlanStrings.jobLocationRequired), findsNothing);
      await tapText(tester, PlanStrings.postJob);
      await play(tester, const Duration(seconds: 2));
      expect(_calls(app, 'POST', '/requests'), hasLength(1));
      expect(_calls(app, 'POST', '/plans'), hasLength(1), reason: 'no second saved project');
    });

    testWidgets('fits a small phone', (tester) async {
      await _open(tester, _buyerApi(), size: const Size(320, 640));
      await _openMatching(tester);
      expect(find.text(PurchasingStrings.useMyLocation), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  });

  group('in Profile & Settings', () {
    testWidgets('My Location shows the saved place and changes it', (tester) async {
      final app = await _open(tester, _buyerApi(), size: const Size(320, 640));
      await _openSettings(tester);
      expect(find.text(AccountStrings.notSet), findsOneWidget);
      expect(find.text(ApplyStrings.point(ProfileKind.seller)), findsNothing);

      await tapText(tester, PurchasingStrings.myLocation);
      await tapText(tester, PurchasingStrings.chooseCity);
      await _pickCity(tester, 'Lahore');
      await tapText(tester, PurchasingStrings.done);

      expect((_calls(app, 'PUT', '/me/preferences').single.data as Map)['location'], _lahore);
      expect(find.text(AccountStrings.notSet), findsNothing);
      expect(find.text('Lahore'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('a craftsman moves the workshop and keeps the rest', (tester) async {
      final app = await _open(tester, _providerApi());
      await _openSettings(tester);
      await tapText(tester, ApplyStrings.point(ProfileKind.craftsman));
      await play(tester);

      await tapText(tester, 'Multan');
      await _pickCity(tester, 'Lahore');
      expect(find.text(ApplyStrings.pinFromCity('Lahore')), findsOneWidget);
      await tapText(tester, ApplyStrings.savePoint);

      expect(_calls(app, 'PUT', '/craftsmen/me').single.data, {
        'display_name': 'Ustad Rafiq',
        'bio': 'Made-to-order furniture.',
        'years_experience': 8,
        'is_available': false,
        'skill_category_ids': [1],
        'offers_delivery': false,
        'delivery_radius_km': null,
        'delivery_base_fee': null,
        'delivery_fee_per_km': null,
        'location': _lahore,
        'city': 'Lahore',
        'address_text': null,
      });
      expect(find.text(ApplyStrings.pointSaved), findsOneWidget);
      expect(find.text(AccountStrings.profileAndSettings), findsWidgets);
    });
  });

  testWidgets('a seller changes the pickup point from the listing form', (tester) async {
    final app = await _open(tester, _providerApi());
    await tapText(tester, ShellStrings.studio);
    await play(tester);
    await tapText(tester, AccountStrings.open(ProfileKind.seller));
    await play(tester);
    await tapText(tester, SellerStrings.addMaterial);
    await fill(tester, SellerStrings.name, 'Oak Offcuts');
    await tester.scrollUntilVisible(
      find.text('Gulgasht, Multan'),
      200,
      scrollable: find.descendant(of: find.byType(Form), matching: find.byType(Scrollable)).first,
    );
    await tapText(tester, SellerStrings.changePickup);
    await play(tester);

    await tapText(tester, 'Multan');
    await _pickCity(tester, 'Lahore');
    await fill(tester, ApplyStrings.address, 'Model Town');
    await tapText(tester, ApplyStrings.savePoint);
    await play(tester);

    final sent = _calls(app, 'PUT', '/sellers/me').single.data as Map;
    expect(sent['business_name'], 'Raza Wood Studio');
    expect(sent['offers_delivery'], true);
    expect(sent['delivery_base_fee'], 300);
    expect(sent['location'], _lahore);
    expect(find.text('Model Town, Lahore'), findsOneWidget, reason: 'back on the listing form');
    await tester.scrollUntilVisible(
      find.text('Oak Offcuts'),
      -200,
      scrollable: find.descendant(of: find.byType(Form), matching: find.byType(Scrollable)).first,
    );
  });

  group('the saved pin', () {
    ApplicationForm form() => ApplicationForm.forProfile(
      ProviderProfile.fromJson(ProfileKind.seller, sellerProfile(status: 'approved').cast()),
    );

    test('stays while the city does and moves with a new city', () {
      final f = form();
      final saved = f.pin;
      f.setCity('Multan');
      expect(f.pin, saved);
      f.setCity('Lahore');
      expect(f.pin, findCity('Lahore')!.centre);
      expect(f.pinSource, PinSource.city);
    });

    test('is dropped for a town that is not in the list', () {
      final f = form()..setCity('Chak 12');
      expect(f.pin, isNull);
      expect(f.city.text, 'Chak 12');
    });

    test('from the phone survives a change of city', () {
      final f = form()..setPin(const GeoPin(31.6, 74.2), PinSource.device);
      f.setCity('Lahore');
      expect(f.pin, const GeoPin(31.6, 74.2));
    });
  });
}
