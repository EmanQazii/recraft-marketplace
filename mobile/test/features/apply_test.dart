import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/location/device_location.dart';
import 'package:recraft/core/location/geo_pin.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/account/domain/capabilities.dart';
import 'package:recraft/features/account/presentation/studio_screen.dart';
import 'package:recraft/features/apply/apply_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/apply_fixtures.dart';
import '../support/fake_backend.dart';
import '../support/fake_picker.dart';
import '../support/test_app.dart';

/// The phone "finds" the user in Multan.
class _FakeLocation extends DeviceLocation {
  const _FakeLocation();

  @override
  Future<GeoPin> current() async => const GeoPin(30.2, 71.47);
}

(int, Object?) Function(RequestOptions) applyApi(
  Map<String, Object?> capabilities, {
  Map<String, Object?>? craftsman,
}) => (r) {
  final body = r.data is Map ? (r.data as Map).cast<String, Object?>() : null;
  return switch ((r.method, r.path)) {
    ('GET', '/me/capabilities') => (200, capabilities),
    ('GET', '/sellers/me') => (404, apiError('PROFILE_NOT_FOUND', 'No seller profile.')),
    ('POST', '/sellers/me') => (201, sellerProfile(body: body)),
    ('POST', '/sellers/me/submit') => (200, sellerProfile(status: 'pending')),
    ('GET', '/craftsmen/me') =>
      craftsman == null
          ? (404, apiError('PROFILE_NOT_FOUND', 'No craftsman profile.'))
          : (200, craftsman),
    ('POST', '/craftsmen/me') => (201, craftsmanProfile(body: body)),
    ('PUT', '/craftsmen/me') => (200, craftsmanProfile(body: body, status: 'rejected')),
    ('POST', '/craftsmen/me/submit') => (200, craftsmanProfile(status: 'pending')),
    ('GET', '/craftsmen/me/portfolio') => (200, <Object>[]),
    ('POST', '/craftsmen/me/portfolio') => (201, {'id': 12, 'title': 'Previous work'}),
    ('POST', '/craftsmen/me/portfolio/12/images') => (201, {'id': 12}),
    _ => defaultApi(r),
  };
};

Future<TestApp> _openStudio(
  WidgetTester tester,
  (int, Object?) Function(RequestOptions) api, {
  Size size = phone,
}) async {
  useScreen(tester, size);
  final app = await TestApp.create(
    signedIn: true,
    stored: onboarded('findMaterials'),
    api: api,
    overrides: [deviceLocationProvider.overrideWithValue(const _FakeLocation())],
  );
  await launch(tester, app);
  await tapText(tester, ShellStrings.studio);
  await play(tester);
  return app;
}

Future<void> _tapInStudio(WidgetTester tester, String text) async {
  final target = find.text(text);
  await tester.scrollUntilVisible(
    target,
    200,
    scrollable: find
        .descendant(of: find.byType(StudioScreen), matching: find.byType(Scrollable))
        .first,
  );
  await tapOn(tester, target);
}

Iterable<RequestOptions> _calls(TestApp app, String method, String path) =>
    app.backend.requests.where((r) => r.method == method && r.path == path);

/// Uploads read real files, which needs real time.
Future<void> _settleUploads(WidgetTester tester) async {
  for (var i = 0; i < 3; i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 150)));
    await play(tester);
  }
}

void main() {
  testWidgets('apply as a seller with a city pin', (tester) async {
    final app = await _openStudio(tester, applyApi(capabilitiesWith()));
    await _tapInStudio(tester, AccountStrings.become(ProfileKind.seller));
    expect(find.text(ApplyStrings.roleTitle), findsOneWidget);
    expect(find.text('Step 1 of 4'), findsOneWidget);

    await tapText(tester, ApplyStrings.continueLabel);
    expect(find.text(ApplyStrings.detailsTitle), findsOneWidget);
    expect(find.text('03001234567'), findsOneWidget);

    // No pin yet: the step stays and says why.
    await tapText(tester, ApplyStrings.continueLabel);
    expect(find.text(ApplyStrings.pinRequired), findsOneWidget);

    // Province, then search the city.
    await tapText(tester, ApplyStrings.provinceHint);
    await tapText(tester, 'Punjab');
    await tapText(tester, ApplyStrings.cityHint);
    expect(find.text(ApplyStrings.cityIn('Punjab')), findsOneWidget);
    await tester.enterText(find.byType(EditableText).last, 'mult');
    await tester.pump();
    expect(find.text('Karachi'), findsNothing);
    await tapText(tester, 'Multan');
    expect(find.text(ApplyStrings.pinFromCity('Multan')), findsOneWidget);
    await fill(tester, ApplyStrings.address, 'Gulgasht Colony');
    await tapText(tester, ApplyStrings.continueLabel);

    expect(find.text(ApplyStrings.sellerInformation), findsOneWidget);
    expect(find.text(ApplyStrings.craftsmanInformation), findsNothing);
    await fill(tester, ApplyStrings.businessName, 'Raza Wood Studio');
    await tapText(tester, ApplyStrings.continueLabel);

    expect(find.text(ApplyStrings.reviewTitle), findsOneWidget);
    expect(find.text('Gulgasht Colony, Multan'), findsOneWidget);
    await tapText(tester, ApplyStrings.submit);
    expect(find.text(ApplyStrings.confirmRequired), findsOneWidget);
    await tapText(tester, ApplyStrings.confirm);
    await tapText(tester, ApplyStrings.submit);
    await play(tester);

    final sent = _calls(app, 'POST', '/sellers/me').single.data as Map;
    expect(sent['business_name'], 'Raza Wood Studio');
    expect(sent['city'], 'Multan');
    expect(sent['address_text'], 'Gulgasht Colony');
    expect(sent['location'], {'lat': 30.1575, 'lng': 71.5249});
    expect(sent['offers_delivery'], false);
    expect(_calls(app, 'POST', '/sellers/me/submit'), hasLength(1));
    expect(_calls(app, 'POST', '/craftsmen/me'), isEmpty);
    expect(find.text(ApplyStrings.submittedTitle), findsOneWidget);
  });

  testWidgets('apply as a craftsman: location, skills and work photos', (tester) async {
    useFakePhoto('bench.jpg');
    final app = await _openStudio(tester, applyApi(capabilitiesWith()));
    await _tapInStudio(tester, AccountStrings.become(ProfileKind.craftsman));
    await tapText(tester, ApplyStrings.continueLabel);

    await tapText(tester, ApplyStrings.useMyLocation);
    expect(find.text(ApplyStrings.pinFromDevice), findsOneWidget);
    // A town that is not in the list can be typed; the device pin stays.
    await tapText(tester, ApplyStrings.cityHintAny);
    await tester.enterText(find.byType(EditableText).last, 'Shah Jamal');
    await tester.pump();
    await tapText(tester, ApplyStrings.useTypedCity('Shah Jamal'));
    expect(find.text('Shah Jamal'), findsOneWidget);
    expect(find.text(ApplyStrings.pinFromDevice), findsOneWidget);
    await tapOn(tester, find.byType(Switch));
    await fill(tester, ApplyStrings.radius, '15');
    await fill(tester, ApplyStrings.baseFee, '200');
    await fill(tester, ApplyStrings.feePerKm, '30');
    await tapText(tester, ApplyStrings.continueLabel);

    // The name defaults to the account's.
    expect(find.text('Amina Khan'), findsWidgets);
    await tapText(tester, ApplyStrings.continueLabel);
    expect(find.text(ApplyStrings.specializationsRequired), findsOneWidget);
    expect(find.text(ApplyStrings.workPhotoRequired), findsOneWidget);
    await tapText(tester, 'Furniture');
    await fill(tester, ApplyStrings.years, '8');
    await tapText(tester, ApplyStrings.addPhotos);
    await tapText(tester, ApplyStrings.continueLabel);

    expect(find.text(ApplyStrings.photosLine(1)), findsOneWidget);
    expect(find.text(ApplyStrings.deliveryLine(15, 200, 30)), findsOneWidget);
    await tapText(tester, ApplyStrings.confirm);
    await tapText(tester, ApplyStrings.submit);
    await _settleUploads(tester);

    final sent = _calls(app, 'POST', '/craftsmen/me').single.data as Map;
    expect(sent['display_name'], 'Amina Khan');
    expect(sent['skill_category_ids'], [1]);
    expect(sent['years_experience'], 8);
    expect(sent['location'], {'lat': 30.2, 'lng': 71.47});
    expect(sent['delivery_radius_km'], 15);
    final project = _calls(app, 'POST', '/craftsmen/me/portfolio').single.data as Map;
    expect(project['category_id'], 1);
    expect(_calls(app, 'POST', '/craftsmen/me/portfolio/12/images'), hasLength(1));
    expect(_calls(app, 'POST', '/craftsmen/me/submit'), hasLength(1));
    expect(find.text(ApplyStrings.submittedTitle), findsOneWidget);

    await tapText(tester, ApplyStrings.viewStatus);
    expect(find.text(ApplyStrings.yourApplications), findsOneWidget);
  });

  testWidgets('status: approved seller and a rejected craftsman resubmits', (tester) async {
    final caps = capabilitiesWith(seller: 'approved', craftsman: 'rejected');
    final app = await _openStudio(
      tester,
      (r) => switch ((r.method, r.path)) {
        ('GET', '/sellers/me') => (200, sellerProfile(status: 'approved')),
        _ => applyApi(
          caps,
          craftsman: craftsmanProfile(
            status: 'rejected',
            reason: 'Please add a clear photo of your completed work.',
            missing: ['portfolio_item_with_photo'],
          ),
        )(r),
      },
    );
    await _tapInStudio(tester, AccountStrings.updateApplication);
    // Rejected: the craftsman role is chosen, and the seller role is not offered.
    expect(
      find.text(ApplyStrings.unavailable(ProfileKind.seller, ProfileStatus.approved)),
      findsOneWidget,
    );
    expect(find.text(ApplyStrings.both), findsNothing);
    await tester.pageBack();
    await play(tester);

    await tester.scrollUntilVisible(
      find.text(AccountStrings.applicationStatus),
      200,
      scrollable: find
          .descendant(of: find.byType(StudioScreen), matching: find.byType(Scrollable))
          .first,
    );
    await tapText(tester, AccountStrings.applicationStatus);
    expect(find.text(ApplyStrings.approvedBody), findsOneWidget);
    expect(find.text(ApplyStrings.openWorkspace), findsOneWidget);
    expect(find.text('Please add a clear photo of your completed work.'), findsOneWidget);
    expect(find.text(ApplyStrings.missing('portfolio_item_with_photo')), findsOneWidget);

    await tapText(tester, ApplyStrings.resubmit);
    expect(find.text(ApplyStrings.roleTitle), findsOneWidget);
    await tapText(tester, ApplyStrings.continueLabel);
    expect(find.text(ApplyStrings.pinSaved), findsOneWidget);
    await tapText(tester, ApplyStrings.continueLabel);
    expect(find.text('Ustad Rafiq'), findsOneWidget);
    expect(find.text('Made-to-order furniture.'), findsOneWidget);
    expect(app.backend.requests.where((r) => r.method != 'GET'), isEmpty);
  });

  testWidgets('application screens fit a small phone', (tester) async {
    await _openStudio(tester, applyApi(capabilitiesWith()), size: const Size(320, 640));
    await _tapInStudio(tester, AccountStrings.become(ProfileKind.seller));
    await tapText(tester, ApplyStrings.both);
    await tapText(tester, ApplyStrings.continueLabel);
    // Searching without a province finds any city and fills in its province.
    await tapText(tester, ApplyStrings.cityHintAny);
    await tester.enterText(find.byType(EditableText).last, 'laho');
    await tester.pump();
    await tapText(tester, 'Lahore');
    expect(find.text('Punjab'), findsOneWidget);
    await tapOn(tester, find.byType(Switch));
    await fill(tester, ApplyStrings.radius, '10');
    await fill(tester, ApplyStrings.baseFee, '150');
    await fill(tester, ApplyStrings.feePerKm, '25');
    await tapText(tester, ApplyStrings.continueLabel);
    await tapText(tester, 'Furniture');
    expect(find.text(ApplyStrings.sellerInformation), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
