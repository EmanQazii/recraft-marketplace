import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/features/explore/explore_strings.dart';
import 'package:recraft/features/notifications/notifications_strings.dart';
import 'package:recraft/features/purchasing/purchasing_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/test_app.dart';

Future<TestApp> _open(WidgetTester tester) async {
  useScreen(tester, phone);
  final app = await TestApp.create(signedIn: true, stored: onboarded('findMaterials'));
  await launch(tester, app);
  return app;
}

/// From Explore: open [title], add it to the items and open Selected Items.
Future<void> _addAndOpenItems(WidgetTester tester, String title) async {
  // On a small phone the listing can start below the fold.
  await tester.ensureVisible(find.text(title).first);
  await tester.pump();
  await tapOn(tester, find.text(title).hitTestable().first);
  await tapText(tester, ExploreStrings.addToItems);
  expect(find.text(PurchasingStrings.added(title)), findsOneWidget);
  await tapText(tester, ExploreStrings.viewItems);
}

Finder _button(String label) => find.widgetWithText(FilledButton, label);

void main() {
  testWidgets('add, change quantity, choose delivery and send the request', (tester) async {
    final app = await _open(tester);
    await _addAndOpenItems(tester, 'Fir Wood Offcuts');

    expect(find.text(PurchasingStrings.selectedItems), findsOneWidget);
    await tapOn(tester, find.bySemanticsLabel('More'));
    expect(find.text('PKR 360'), findsWidgets);

    await tapText(tester, PurchasingStrings.continueToRequest);
    expect(find.text('Amina Khan'), findsOneWidget);
    final fee = find.text('+ PKR 250 delivery');
    await tester.scrollUntilVisible(fee, 150, scrollable: find.byType(Scrollable).first);
    expect(fee, findsOneWidget);
    final reason = find.text('Platform transport is not offered for this item yet.');
    await tester.scrollUntilVisible(reason, 150, scrollable: find.byType(Scrollable).first);
    expect(reason, findsOneWidget);

    await tapText(tester, 'Seller delivery');
    await tapOn(tester, _button(PurchasingStrings.submit));
    expect(find.text(PurchasingStrings.addressRequired), findsOneWidget);
    expect(app.backend.requests.where((r) => r.method == 'POST' && r.path == '/orders'), isEmpty);

    await fill(tester, PurchasingStrings.address, 'House 4, Gulgasht');
    await tapOn(tester, _button(PurchasingStrings.submit));

    final sent = app.backend.requests.lastWhere((r) => r.path == '/orders').data as Map;
    expect(sent['listing_id'], 1);
    expect(sent['quantity'], 2);
    expect(sent['expected_unit_price'], 180);
    expect(sent['delivery_method'], 'seller_delivery');
    expect(sent['ship_to'], {'address': 'House 4, Gulgasht'});

    expect(find.text(PurchasingStrings.submittedTitle), findsOneWidget);
    expect(find.text('RC-501'), findsOneWidget);
  });

  testWidgets('a delivery location chosen at checkout is saved and used for the fees', (
    tester,
  ) async {
    final app = await _open(tester);
    await _addAndOpenItems(tester, 'Fir Wood Offcuts');
    await tapText(tester, PurchasingStrings.continueToRequest);
    expect(find.text(PurchasingStrings.noLocationBody), findsOneWidget);

    await tapText(tester, PurchasingStrings.chooseCity);
    await tester.enterText(find.byType(EditableText).last, 'Lahore');
    await play(tester);
    await tapOn(tester, find.text('Lahore').last);

    final saved = app.backend.requests.lastWhere((r) => r.method == 'PUT').data as Map;
    expect(saved['location'], {'lat': 31.5204, 'lng': 74.3587});
    expect(saved['styles'], ['rustic'], reason: 'the other preferences are sent back unchanged');
    final estimate = app.backend.requests.lastWhere((r) => r.path == '/delivery/estimate');
    expect(estimate.queryParameters['lat'], 31.5204);
    expect(find.text('Lahore'), findsOneWidget);
    expect(find.text(PurchasingStrings.cityCentreNote), findsOneWidget);

    await tapText(tester, 'Seller delivery');
    await fill(tester, PurchasingStrings.address, 'House 4, Model Town');
    await tapOn(tester, _button(PurchasingStrings.submit));
    final sent = app.backend.requests.lastWhere((r) => r.path == '/orders').data as Map;
    expect(sent['ship_to'], {
      'address': 'House 4, Model Town',
      'location': {'lat': 31.5204, 'lng': 74.3587},
    });
  });

  testWidgets('items that fail stay selected and say why', (tester) async {
    await _open(tester);
    await _addAndOpenItems(tester, 'Fir Wood Offcuts');
    await tester.pageBack();
    await play(tester);
    await tester.pageBack();
    await play(tester);
    await _addAndOpenItems(tester, 'Reclaimed Timber');

    await tapText(tester, PurchasingStrings.continueToRequest);
    await tapOn(tester, _button(PurchasingStrings.submitMany(2)));

    expect(find.text(PurchasingStrings.partlyTitle), findsOneWidget);
    expect(find.text('You already have an open order for this item.'), findsOneWidget);
    await tapText(tester, PurchasingStrings.backToItems);
    expect(find.text('Reclaimed Timber'), findsOneWidget);
    expect(find.text('Fir Wood Offcuts'), findsNothing);
  });

  testWidgets('a request can be found from Activity and cancelled', (tester) async {
    final app = await _open(tester);
    await tapText(tester, ShellStrings.activity);
    await tapText(tester, NotificationsStrings.myPurchaseRequests);
    expect(find.text('RC-501 · Multan Timber Yard · 4 December 2026'), findsOneWidget);

    await tapText(tester, 'Fir Wood Offcuts');
    expect(find.text('Waiting for the seller to review your request.'), findsOneWidget);
    await tapOn(tester, find.widgetWithText(OutlinedButton, PurchasingStrings.cancelRequest));
    expect(find.text(PurchasingStrings.cancelTitle), findsOneWidget);
    await tapOn(tester, _button(PurchasingStrings.cancelRequest));

    expect(
      app.backend.requests.any((r) => r.method == 'POST' && r.path == '/orders/501/cancel'),
      isTrue,
    );
  });

  testWidgets('purchasing screens fit a small phone', (tester) async {
    useScreen(tester, const Size(320, 568));
    await launch(tester, await TestApp.create(signedIn: true, stored: onboarded('findMaterials')));
    await _addAndOpenItems(tester, 'Fir Wood Offcuts');
    expect(tester.takeException(), isNull);
    await tapText(tester, PurchasingStrings.continueToRequest);
    expect(tester.takeException(), isNull);
  });
}
