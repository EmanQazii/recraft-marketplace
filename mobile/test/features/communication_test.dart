import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/widgets/feedback/unread_dot.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/chat/chat_strings.dart';
import 'package:recraft/features/chat/domain/conversation.dart';
import 'package:recraft/features/notifications/notifications_strings.dart';
import 'package:recraft/features/purchasing/purchasing_strings.dart';
import 'package:recraft/features/saved/domain/saved_item.dart';
import 'package:recraft/features/saved/saved_strings.dart';
import 'package:recraft/features/seller/seller_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/communication_fixtures.dart';
import '../support/explore_fixtures.dart' show order;
import '../support/seller_fixtures.dart';
import '../support/test_app.dart';

(int, Object?) api(RequestOptions r) {
  final body = r.data is Map ? r.data as Map : const {};
  return switch ((r.method, r.path)) {
    ('GET', '/notifications') => (200, page(notifications)),
    ('POST', final path) when path.startsWith('/notifications/') && path.endsWith('/read') => (
      200,
      notifications.first,
    ),
    ('POST', '/notifications/read-all') => (200, {'updated': 2}),
    ('GET', '/saved') => (
      200,
      page(
        r.queryParameters['type'] == null
            ? savedItems
            : savedItems.where((i) => i['item_type'] == r.queryParameters['type']).toList(),
      ),
    ),
    ('GET', '/conversations') => (200, page([conversation()])),
    ('POST', '/conversations') => (201, conversation(unread: 0)),
    ('GET', '/conversations/40') => (200, conversation()),
    ('GET', '/conversations/40/messages') =>
      r.queryParameters['after'] == null
          ? (
              200,
              [
                message(1, 'Hi, is self-pickup available in Multan?', mine: true, minutesAgo: 40),
                message(2, 'Your offcuts are ready for collection.'),
              ],
            )
          : (200, <Object>[]),
    ('POST', '/conversations/40/messages') => (
      201,
      message(3, body['body'] as String, mine: true, minutesAgo: 0),
    ),
    ('POST', '/conversations/40/read') => (200, {'updated': 1}),
    ('GET', '/me/capabilities') => (200, sellerCapabilities),
    ('GET', '/orders/501') => (200, order(501)),
    _ => defaultApi(r),
  };
}

Future<TestApp> _open(WidgetTester tester) async {
  useScreen(tester, phone);
  final app = await TestApp.create(signedIn: true, stored: onboarded('findMaterials'), api: api);
  await launch(tester, app);
  return app;
}

bool _called(TestApp app, String method, String path) =>
    app.backend.requests.any((r) => r.method == method && r.path == path);

int _unreadDots(WidgetTester tester) =>
    tester.widgetList<UnreadDot>(find.byType(UnreadDot)).where((d) => d.visible).length;

void main() {
  testWidgets('Activity groups updates by day, filters by chip and opens the item', (tester) async {
    final app = await _open(tester);
    await tapText(tester, ShellStrings.activity);

    expect(find.text('Today'), findsOneWidget);
    expect(find.text('Yesterday'), findsOneWidget);
    expect(find.text(NotificationsStrings.purchaseRequestUpdate), findsOneWidget);
    expect(find.text('Order #501 was confirmed'), findsOneWidget);

    await tapText(tester, NotificationsStrings.allActivity);
    await tapText(tester, NotificationsStrings.selling);
    expect(
      app.backend.requests.any(
        (r) => r.path == '/notifications' && r.queryParameters['chip'] == 'selling',
      ),
      isTrue,
    );
    await tapText(tester, NotificationsStrings.selling);
    await tapText(tester, NotificationsStrings.allActivity);

    await tapText(tester, 'Order #501 was confirmed');
    expect(_called(app, 'POST', '/notifications/1/read'), isTrue);
    expect(find.text(PurchasingStrings.requestDetails), findsOneWidget);
  });

  testWidgets('Notifications show unread dots, the rejection reason and mark all read', (
    tester,
  ) async {
    final app = await _open(tester);
    await tapOn(tester, find.byTooltip(ShellStrings.notifications).first);

    expect(find.text(NotificationsStrings.notifications), findsOneWidget);
    expect(find.text(NotificationsStrings.rejectionReason), findsOneWidget);
    expect(find.text('Add a clear photo of the full item.'), findsOneWidget);
    expect(find.text(NotificationsStrings.editAndResubmit), findsOneWidget);
    expect(_unreadDots(tester), 2);

    await tapText(tester, NotificationsStrings.markAllRead);
    expect(_called(app, 'POST', '/notifications/read-all'), isTrue);
    expect(find.text(NotificationsStrings.markedAllRead), findsOneWidget);
    expect(_unreadDots(tester), 0);

    await tapText(tester, NotificationsStrings.editAndResubmit);
    expect(find.text(SellerStrings.editTitle), findsOneWidget);
  });

  testWidgets('Saved Items lists by kind and removes an item', (tester) async {
    final app = await _open(tester);
    await tapOn(tester, find.bySemanticsLabel('Profile & Settings').first);
    await tapText(tester, AccountStrings.savedItems);

    expect(find.text(SavedStrings.title), findsOneWidget);
    expect(find.text('Fir Wood Offcuts'), findsOneWidget);
    expect(find.text('PKR 180'), findsOneWidget);
    expect(find.text(SavedStrings.view(SavedType.template)), findsOneWidget);

    await tapText(tester, 'Project Ideas');
    expect(
      app.backend.requests.any(
        (r) => r.path == '/saved' && r.queryParameters['type'] == 'template',
      ),
      isTrue,
    );
    expect(find.text('Fir Wood Offcuts'), findsNothing);

    await tapText(tester, 'All');
    await tapOn(tester, find.text(SavedStrings.remove).first);
    expect(_called(app, 'DELETE', '/saved/listing/1'), isTrue);
    expect(find.text('Fir Wood Offcuts'), findsNothing);
    expect(find.text(SavedStrings.removed), findsOneWidget);
  });

  testWidgets('Chat lists threads, opens one, marks it read and sends a message', (tester) async {
    final app = await _open(tester);
    await tapText(tester, ShellStrings.chat);

    expect(find.text('Farah Khan'), findsOneWidget);
    expect(find.text('Seller · Fir Wood Offcuts'), findsOneWidget);

    await tapText(tester, 'Farah Khan');
    expect(find.text(ChatStrings.related(ChatContext.listing)), findsOneWidget);
    expect(find.text('Hi, is self-pickup available in Multan?'), findsOneWidget);
    expect(find.text('Your offcuts are ready for collection.'), findsOneWidget);
    expect(_called(app, 'POST', '/conversations/40/read'), isTrue);

    await tester.enterText(find.byType(TextField), 'See you at 5 pm.');
    await tester.pump();
    await tapOn(tester, find.byTooltip(ChatStrings.send));
    expect(_called(app, 'POST', '/conversations/40/messages'), isTrue);
    expect(find.text('See you at 5 pm.'), findsOneWidget);
  });

  testWidgets('Contact Seller on a listing opens the thread about it', (tester) async {
    final app = await _open(tester);
    await tapOn(tester, find.text('Fir Wood Offcuts').hitTestable().first);
    await tapText(tester, 'Contact Seller');

    final open = app.backend.requests.firstWhere(
      (r) => r.method == 'POST' && r.path == '/conversations',
    );
    expect(open.data, {'context_type': 'listing', 'context_id': 1});
    expect(find.text(ChatStrings.write), findsOneWidget);
    expect(find.text('Farah Khan'), findsOneWidget);
  });
}
