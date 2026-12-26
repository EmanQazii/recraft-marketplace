import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/network/api_client.dart';
import 'package:recraft/core/widgets/selection/segmented_tabs.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/account/domain/capabilities.dart';
import 'package:recraft/features/insights/data/insights_repository.dart';
import 'package:recraft/features/insights/domain/insights.dart';
import 'package:recraft/features/insights/insights_strings.dart';
import 'package:recraft/features/seller/presentation/widgets/listing_cards.dart';
import 'package:recraft/features/seller/seller_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/explore_fixtures.dart';
import '../support/fake_picker.dart';
import '../support/insights_fixtures.dart';
import '../support/seller_fixtures.dart';
import '../support/test_app.dart';

(int, Object?) sellerApi(RequestOptions r) {
  final body = r.data is Map ? r.data as Map : const {};
  final listings = [
    sellerListing(5, 'Fir Wood Offcuts'),
    sellerListing(6, 'Reclaimed Timber', status: 'pending_review', price: 250),
    sellerListing(
      7,
      'Hardwood Boards',
      status: 'rejected',
      price: 120,
      rejectionReason: 'Add a clear photo of the full item, then edit and resubmit.',
    ),
  ];
  final status = r.queryParameters['status'];
  return switch ((r.method, r.path)) {
    ('GET', '/me/capabilities') => (200, sellerCapabilities),
    ('GET', '/me/stats') => (200, sellerStats),
    ('GET', '/sellers/me') => (200, sellerProfile),
    ('GET', '/sellers/me/insights') => (200, insightsReport('seller')),
    ('GET', '/sellers/me/insights/statement') => (200, 'statement'),
    ('GET', '/sellers/me/listings') => (
      200,
      page([
        for (final l in listings)
          if (status == null || l['status'] == status) l,
      ]),
    ),
    ('GET', '/sellers/me/listings/5') => (200, listings.first),
    ('PUT', '/listings/5') => (
      200,
      sellerListing(5, 'Fir Wood Offcuts', price: body['price'] as int),
    ),
    ('POST', '/listings/5/archive') => (
      200,
      sellerListing(5, 'Fir Wood Offcuts', status: 'archived'),
    ),
    ('POST', '/listings') => (
      201,
      sellerListing(9, body['title'] as String, status: 'draft', withPhoto: false),
    ),
    ('POST', '/listings/9/images') => (201, sellerListing(9, 'Pine Planks', status: 'draft')),
    ('POST', '/listings/9/submit') => (
      200,
      sellerListing(9, 'Pine Planks', status: 'pending_review'),
    ),
    ('GET', '/orders') when r.queryParameters['role'] == 'selling' => (
      200,
      page([sellerOrder(601), sellerOrder(602, status: 'confirmed')]),
    ),
    ('GET', '/orders/601') => (200, sellerOrder(601)),
    ('POST', '/orders/601/confirm') => (200, sellerOrder(601, status: 'confirmed')),
    _ => defaultApi(r),
  };
}

Future<TestApp> _openWorkspace(
  WidgetTester tester, {
  Size size = phone,
  List<Override> overrides = const [],
}) async {
  useScreen(tester, size);
  final app = await TestApp.create(
    signedIn: true,
    stored: onboarded('findMaterials'),
    api: sellerApi,
    overrides: overrides,
  );
  await launch(tester, app);
  await tapText(tester, ShellStrings.studio);
  await play(tester);
  await tapText(tester, AccountStrings.open(ProfileKind.seller));
  await play(tester);
  return app;
}

Iterable<RequestOptions> _calls(TestApp app, String method, String path) =>
    app.backend.requests.where((r) => r.method == method && r.path == path);

void main() {
  testWidgets('the workspace shows counts, listings and requests', (tester) async {
    await _openWorkspace(tester);
    expect(find.text(SellerStrings.workspaceTitle), findsOneWidget);
    expect(find.text(SellerStrings.activeListings), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('1'), findsOneWidget);
    expect(find.widgetWithText(SellerListingRow, 'Fir Wood Offcuts'), findsOneWidget);
    expect(find.widgetWithText(SellerListingRow, 'Pending Review'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Hamza Ali').first,
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Hamza Ali'), findsWidgets);
  });

  testWidgets('my listings: tabs, rejection reason and deactivate', (tester) async {
    final app = await _openWorkspace(tester);
    await tapText(tester, SellerStrings.manageAll);
    expect(find.text(SellerStrings.listingsTitle), findsOneWidget);
    expect(find.text('PKR 180 / piece'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(SellerStrings.rejectionReason),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text(SellerStrings.rejectionReason), findsOneWidget);

    await tapOn(
      tester,
      find.descendant(of: find.byType(SegmentedTabs), matching: find.text('Active')),
    );
    expect(
      app.backend.requests.any(
        (r) => r.path == '/sellers/me/listings' && r.queryParameters['status'] == 'active',
      ),
      isTrue,
    );
    expect(find.text('Reclaimed Timber'), findsNothing);

    await tapOn(tester, find.byTooltip(SellerStrings.moreOptions).first);
    expect(find.text(SellerStrings.optionsTitle), findsOneWidget);
    await tapText(tester, SellerStrings.deactivate);
    expect(find.text(SellerStrings.deactivateTitle), findsOneWidget);
    await tapText(tester, SellerStrings.deactivate);
    await play(tester);
    expect(_calls(app, 'POST', '/listings/5/archive'), hasLength(1));
  });

  testWidgets('add a material: required fields, then preview and submit', (tester) async {
    useFakePhoto('pine.jpg');

    final app = await _openWorkspace(tester);
    await tapText(tester, SellerStrings.addMaterial);
    expect(find.text(SellerStrings.createTitle), findsOneWidget);

    await tapText(tester, SellerStrings.preview);
    expect(find.text(SellerStrings.requiredTitle), findsOneWidget);
    await tapText(tester, SellerStrings.backToListing);

    await tapText(tester, SellerStrings.addPhotos);
    expect(find.text(SellerStrings.cover), findsOneWidget);
    await fill(tester, SellerStrings.name, 'Pine Planks');
    await tapText(tester, SellerStrings.categoryHint);
    await tapText(tester, 'Solid Wood');
    await tapText(tester, 'Fir');
    expect(find.text('Solid Wood · Fir'), findsOneWidget);
    await fill(tester, SellerStrings.description, 'Straight planks from a shop fit-out.');
    await fill(tester, SellerStrings.length('in'), '36');
    await fill(tester, SellerStrings.width('in'), '6');
    await fill(tester, SellerStrings.thickness('in'), '1');
    await fill(tester, SellerStrings.quantity, '10');
    await tapText(tester, SellerStrings.conditionHint);
    await tapText(tester, 'Good');
    await fill(tester, SellerStrings.price, '200');
    expect(find.text('Gulgasht, Multan'), findsOneWidget);

    await tapText(tester, SellerStrings.preview);
    expect(find.text(SellerStrings.previewTitle), findsOneWidget);
    expect(find.text('PKR 200 / piece'), findsOneWidget);
    await tapText(tester, SellerStrings.submit);
    // The photo upload reads the file, which needs real time.
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 300)));
    await play(tester);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
    await play(tester);

    final created = _calls(app, 'POST', '/listings').single.data as Map;
    expect(created['title'], 'Pine Planks');
    expect(created['material_type_id'], 11);
    expect(created['length'], 36);
    expect(created['size_unit'], 'in');
    expect(created['thickness_unit'], 'in');
    expect(created['grade'], 'B');
    expect(created['price'], 200);
    expect(created['delivery_available'], isTrue);
    expect(_calls(app, 'POST', '/listings/9/images'), hasLength(1));
    expect(_calls(app, 'POST', '/listings/9/submit'), hasLength(1));
    expect(find.text(SellerStrings.submittedTitle), findsOneWidget);
  });

  testWidgets('edit a listing and save changes', (tester) async {
    final app = await _openWorkspace(tester);
    await tapOn(tester, find.widgetWithText(SellerListingRow, 'Fir Wood Offcuts'));
    await play(tester);
    expect(find.text(SellerStrings.editTitle), findsOneWidget);
    expect(find.text('Solid Wood · Fir'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(SellerStrings.price),
      200,
      scrollable: find.descendant(of: find.byType(Form), matching: find.byType(Scrollable)).first,
    );
    await fill(tester, SellerStrings.price, '220');
    await tapText(tester, SellerStrings.preview);
    await tapText(tester, SellerStrings.saveChanges);
    await play(tester);
    final sent = _calls(app, 'PUT', '/listings/5').single.data as Map;
    expect(sent['price'], 220);
    expect(sent['length'], 900);
    expect(sent['size_unit'], 'mm');
    expect(find.text(SellerStrings.savedTitle), findsOneWidget);
  });

  testWidgets('accept a purchase request', (tester) async {
    final app = await _openWorkspace(tester);
    await tapText(tester, SellerStrings.viewAllRequests);
    expect(find.text(SellerStrings.requestsTitle), findsOneWidget);
    expect(find.text('Accepted'), findsOneWidget);
    await tapOn(tester, find.text(SellerStrings.viewRequest).first);
    expect(find.text(SellerStrings.requestDetails), findsOneWidget);
    expect(find.text('The request is waiting for a response.'), findsOneWidget);
    expect(find.text(SellerStrings.changeFee), findsOneWidget);

    await tapText(tester, SellerStrings.accept);
    expect(find.text(SellerStrings.acceptTitle), findsOneWidget);
    await tapText(tester, SellerStrings.accept);
    await play(tester);
    expect(_calls(app, 'POST', '/orders/601/confirm'), hasLength(1));
  });

  testWidgets('seller screens fit a small phone', (tester) async {
    await _openWorkspace(tester, size: const Size(320, 640));
    await tapText(tester, SellerStrings.addMaterial);
    await tester.scrollUntilVisible(
      find.text(SellerStrings.pickupAvailable),
      200,
      scrollable: find.descendant(of: find.byType(Form), matching: find.byType(Scrollable)).first,
    );
    await tester.pageBack();
    await play(tester);
    await tapText(tester, SellerStrings.manageAll);
    await tester.pageBack();
    await play(tester);
    await tapText(tester, SellerStrings.viewAllRequests);
    await tapOn(tester, find.text(SellerStrings.viewRequest).first);
    expect(tester.takeException(), isNull);
  });

  testWidgets('insights: earnings, statement, period choice and statement download', (
    tester,
  ) async {
    final shared = <DownloadedFile>[];
    final app = await _openWorkspace(
      tester,
      overrides: [shareFileProvider.overrideWithValue((file) async => shared.add(file))],
    );
    await tapText(tester, InsightsStrings.open);
    expect(find.text(InsightsStrings.title), findsOneWidget);
    expect(find.text('PKR 1,800'), findsWidgets);
    expect(find.text('PKR 200'), findsOneWidget);
    expect(find.text(InsightsStrings.up('50%')), findsOneWidget);
    expect(find.text(InsightsStrings.rightNow), findsOneWidget);
    final calls = app.backend.requests.where((r) => r.path == '/sellers/me/insights');
    expect(calls.last.queryParameters['start'], isNotNull);
    await tapText(tester, InsightsStrings.ranges[1]);
    final now = DateTime.now();
    expect(
      app.backend.requests
          .where((r) => r.path == '/sellers/me/insights')
          .last
          .queryParameters['start'],
      isoDay(DateTime(now.year, now.month - 1)),
    );

    await tester.scrollUntilVisible(
      find.text('Fir Wood Offcuts'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Order #601, 2 Jun 2026'), findsOneWidget);
    expect(find.text('Teak Planks'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text(InsightsStrings.downloadStatement),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tapOn(tester, find.text(InsightsStrings.downloadStatement));
    await tapText(tester, InsightsStrings.pdf);
    final download = app.backend.requests.lastWhere(
      (r) => r.path == '/sellers/me/insights/statement',
    );
    expect(download.queryParameters['format'], 'pdf');
    expect(shared, hasLength(1));
    expect(tester.takeException(), isNull);
  });
}
