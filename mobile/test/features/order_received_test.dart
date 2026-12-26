import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/features/notifications/notifications_strings.dart';
import 'package:recraft/features/purchasing/purchasing_strings.dart';
import 'package:recraft/features/reviews/reviews_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/explore_fixtures.dart';
import '../support/test_app.dart';

/// A ready order the buyer can mark received or dispute; once received it waits for a review.
(int, Object?) Function(RequestOptions) _api() {
  var completed = false;
  var reviewed = false;
  Map<String, Object?> current() => completed
      ? order(501, status: 'completed', actions: ['dispute'])
      : order(501, status: 'ready', actions: ['cancel', 'received', 'dispute']);
  return (r) {
    final body = r.data is Map ? r.data as Map : const {};
    return switch ((r.method, r.path)) {
      ('GET', '/orders') => (200, page([current()])),
      ('GET', '/orders/501') => (200, current()),
      ('POST', '/orders/501/received') => () {
        completed = true;
        return (200, current());
      }(),
      ('POST', '/orders/501/dispute') => (
        200,
        {...current(), 'status': 'disputed', 'actions': <String>[]},
      ),
      ('GET', '/reviews/to-write') => (
        200,
        completed && !reviewed
            ? [
                {
                  'kind': 'order',
                  'job_id': null,
                  'order_id': 501,
                  'craftsman_id': null,
                  'seller_id': 3,
                  'provider_name': 'Multan Timber Yard',
                  'title': 'Fir Wood Offcuts',
                  'completed_at': '2026-12-05T10:00:00Z',
                },
              ]
            : <Object>[],
      ),
      ('POST', '/reviews') => () {
        reviewed = true;
        return (
          201,
          {
            'id': 9,
            'rating': body['rating'],
            'comment': body['comment'],
            'reviewer_name': 'Ayesha',
            'item_title': 'Fir Wood Offcuts',
            'reply': null,
            'created_at': '2026-12-05T11:00:00Z',
          },
        );
      }(),
      _ => defaultApi(r),
    };
  };
}

Future<TestApp> _openOrder(WidgetTester tester) async {
  useScreen(tester, phone);
  final app = await TestApp.create(
    signedIn: true,
    stored: onboarded('findMaterials'),
    api: _api(),
  );
  await launch(tester, app);
  await tapText(tester, ShellStrings.activity);
  await tapText(tester, NotificationsStrings.myPurchaseRequests);
  await tapText(tester, 'Fir Wood Offcuts');
  return app;
}

Finder _filled(String label) => find.widgetWithText(FilledButton, label);

void main() {
  testWidgets('the buyer marks a ready order received, then rates the seller', (tester) async {
    final app = await _openOrder(tester);
    await tapOn(tester, _filled(PurchasingStrings.received));
    expect(find.text(PurchasingStrings.receivedTitle), findsOneWidget);
    await tapOn(tester, _filled(PurchasingStrings.receivedConfirm));
    expect(
      app.backend.requests.any((r) => r.method == 'POST' && r.path == '/orders/501/received'),
      isTrue,
    );

    final prompt = find.text(ReviewsStrings.rateWho('Multan Timber Yard'));
    await tester.scrollUntilVisible(prompt, 200, scrollable: find.byType(Scrollable).first);
    await play(tester);
    await tapOn(tester, find.bySemanticsLabel(RegExp('^4 stars')));
    expect(_filled(ReviewsStrings.submit), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'Clean offcuts, on time.');
    await tapOn(tester, _filled(ReviewsStrings.submit));

    final post = app.backend.requests.lastWhere((r) => r.method == 'POST' && r.path == '/reviews');
    expect(post.data, {'order_id': 501, 'rating': 4, 'comment': 'Clean offcuts, on time.'});
    expect(find.text(ReviewsStrings.thanks), findsOneWidget);
  });

  testWidgets("I Didn't Receive It sends the order to ReCraft as a dispute", (tester) async {
    final app = await _openOrder(tester);
    await tapOn(tester, find.widgetWithText(OutlinedButton, PurchasingStrings.notReceived));
    expect(find.text(PurchasingStrings.disputeTitle), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'The driver never came.');
    await tapOn(tester, _filled(PurchasingStrings.disputeSend));

    final post = app.backend.requests.lastWhere(
      (r) => r.method == 'POST' && r.path == '/orders/501/dispute',
    );
    expect((post.data as Map)['reason'], 'The driver never came.');
    expect(find.text(PurchasingStrings.disputeSent), findsOneWidget);
  });
}
