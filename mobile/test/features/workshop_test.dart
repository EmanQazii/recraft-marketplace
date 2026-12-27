import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/constants/app_strings.dart';
import 'package:recraft/core/network/api_client.dart';
import 'package:recraft/features/account/account_strings.dart';
import 'package:recraft/features/account/domain/capabilities.dart';
import 'package:recraft/features/account/presentation/studio_screen.dart';
import 'package:recraft/features/insights/data/insights_repository.dart';
import 'package:recraft/features/insights/domain/insights.dart';
import 'package:recraft/features/insights/insights_strings.dart';
import 'package:recraft/features/seller/seller_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';
import 'package:recraft/features/workshop/presentation/workshop_screen.dart';
import 'package:recraft/features/workshop/workshop_strings.dart';

import '../support/explore_fixtures.dart';
import '../support/insights_fixtures.dart';
import '../support/test_app.dart';
import '../support/workshop_fixtures.dart';

(int, Object?) workshopApi(RequestOptions r) {
  final body = r.data is Map ? r.data as Map : const {};
  return switch ((r.method, r.path)) {
    ('GET', '/me/capabilities') => (200, craftsmanCapabilities),
    ('GET', '/craftsmen/me/insights') => (200, insightsReport('craftsman')),
    ('GET', '/craftsmen/me/insights/statement') => (200, 'statement'),
    ('GET', '/me/stats') => (
      200,
      {
        'seller': null,
        'craftsman': {'jobs_active': 1},
      },
    ),
    ('GET', '/requests') when r.queryParameters['role'] == 'crafting' => (
      200,
      page([invitedRequest(77), invitedRequest(78, invitationStatus: 'quoted')]),
    ),
    ('GET', '/requests/open-jobs') => (200, page([openJob(90)])),
    ('GET', '/requests/90') => (200, publicJobRequest(90)),
    ('POST', '/requests/90/hide') => (204, null),
    ('GET', '/requests/77') => (200, invitedRequest(77)),
    ('GET', '/requests/77/quote-draft') => (200, quoteDraft),
    ('POST', '/requests/77/quotes') => (201, invitedRequest(77, invitationStatus: 'quoted')),
    ('POST', '/requests/77/decline') => (200, invitedRequest(77, invitationStatus: 'declined')),
    ('GET', '/jobs') => (200, page([job(88)])),
    ('GET', '/jobs/88') => (200, job(88)),
    ('POST', '/jobs/88/ready') => (
      200,
      job(88, status: 'ready', actions: ['complete', 'record_payment']),
    ),
    ('POST', '/jobs/88/payments') => (201, job(88)),
    ('GET', '/craftsmen/me/services') => (200, services),
    ('PUT', '/craftsmen/me/services') => (200, {'services': body['services']}),
    ('GET', '/craftsmen/me/portfolio') => (
      200,
      [portfolioItem(1, 'Timber Planter'), portfolioItem(2, 'Tile Coasters', status: 'pending')],
    ),
    ('DELETE', '/craftsmen/me/portfolio/1') => (204, null),
    ('GET', '/craftsmen/me/products') => (200, page([craftsmanProduct(3, 'Reclaimed Bench')])),
    ('GET', '/craftsmen/me/products/3') => (200, craftsmanProduct(3, 'Reclaimed Bench')),
    ('PUT', '/products/3') => (200, craftsmanProduct(3, 'Reclaimed Bench')),
    _ => defaultApi(r),
  };
}

Future<TestApp> _openWorkshop(
  WidgetTester tester, {
  Size size = phone,
  List<Override> overrides = const [],
}) async {
  useScreen(tester, size);
  final app = await TestApp.create(
    signedIn: true,
    stored: onboarded('findMaterials'),
    api: workshopApi,
    overrides: overrides,
  );
  await launch(tester, app);
  await tapText(tester, ShellStrings.studio);
  await play(tester);
  final open = find.text(AccountStrings.open(ProfileKind.craftsman));
  await tester.scrollUntilVisible(
    open,
    200,
    scrollable: find
        .descendant(of: find.byType(StudioScreen), matching: find.byType(Scrollable))
        .first,
  );
  await tapOn(tester, open);
  await play(tester);
  return app;
}

Iterable<RequestOptions> _calls(TestApp app, String method, String path) =>
    app.backend.requests.where((r) => r.method == method && r.path == path);

void main() {
  testWidgets('the workspace shows new requests and active jobs', (tester) async {
    await _openWorkshop(tester);
    expect(find.text(WorkshopStrings.workspaceTitle), findsOneWidget);
    expect(find.text(WorkshopStrings.newRequests), findsOneWidget);
    expect(find.text('1'), findsNWidgets(2));
    expect(find.text(WorkshopStrings.buyer('Amina Khan')), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(WorkshopStrings.buyer('Hamza Ali')),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text(WorkshopStrings.buyer('Hamza Ali')), findsOneWidget);
  });

  testWidgets('submit a quote from the draft', (tester) async {
    final app = await _openWorkshop(tester);
    await tapOn(tester, find.text(WorkshopStrings.viewAll).first);
    expect(find.text(WorkshopStrings.requestsTitle), findsOneWidget);
    await tapOn(tester, find.text(WorkshopStrings.viewRequest).first);
    expect(find.text(WorkshopStrings.requestDetails), findsOneWidget);
    expect(find.text('You arrange them'), findsOneWidget);

    await tapText(tester, WorkshopStrings.submitQuote);
    expect(find.text(WorkshopStrings.quoteTitle), findsOneWidget);
    expect(find.text('Reclaimed Timber'), findsOneWidget);
    // 6000 labour + 500 + 800 materials + 200 extras.
    expect(find.text('PKR 7,500'), findsOneWidget);
    await fill(tester, WorkshopStrings.labourFee, '7000');
    await fill(tester, WorkshopStrings.timeline, '6');
    expect(find.text('PKR 8,500'), findsOneWidget);
    await tapText(tester, WorkshopStrings.sendQuote);
    await play(tester);

    final sent = _calls(app, 'POST', '/requests/77/quotes').single.data as Map;
    expect(sent['labour_fee'], 7000);
    expect(sent['timeline_days'], 6);
    expect(sent['leg2_method'], 'collect');
    expect((sent['materials'] as List).map((m) => (m as Map)['source']), [
      'marketplace',
      'craftsman',
    ]);
    expect(find.text(WorkshopStrings.quoteSentTitle), findsOneWidget);
  });

  testWidgets('job board: a public job nearby, opened and hidden', (tester) async {
    final app = await _openWorkshop(tester);
    await tapOn(tester, find.text(WorkshopStrings.viewAll).first);
    await tapText(tester, WorkshopStrings.jobBoard);
    await play(tester);
    expect(find.text('Oak Study Desk'), findsOneWidget);
    expect(find.text('3.2 km away · PKR 15,000'), findsOneWidget);
    expect(find.text(WorkshopStrings.matchesServices), findsOneWidget);

    await tapText(tester, 'Oak Study Desk');
    expect(find.text(WorkshopStrings.publicJobNote), findsOneWidget);
    expect(find.text('Public job'), findsOneWidget);
    expect(find.text(WorkshopStrings.submitQuote), findsOneWidget);
    await tapText(tester, WorkshopStrings.notInterested);
    await play(tester);
    expect(_calls(app, 'POST', '/requests/90/hide'), hasLength(1));
    expect(find.text(WorkshopStrings.hidden), findsOneWidget);
  });

  testWidgets('decline a request with a reason', (tester) async {
    final app = await _openWorkshop(tester);
    await tapOn(tester, find.text(WorkshopStrings.viewRequest).first);
    await tapText(tester, WorkshopStrings.decline);
    expect(find.text(WorkshopStrings.declineTitle), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'Fully booked.');
    await tapText(tester, WorkshopStrings.decline);
    await play(tester);
    final sent = _calls(app, 'POST', '/requests/77/decline').single.data as Map;
    expect(sent['reason'], 'Fully booked.');
  });

  testWidgets('a job: mark ready and record a payment', (tester) async {
    final app = await _openWorkshop(tester);
    await tester.scrollUntilVisible(
      find.text(WorkshopStrings.viewJob),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tapText(tester, WorkshopStrings.viewJob);
    expect(find.text(WorkshopStrings.jobDetails), findsOneWidget);
    expect(find.text('PKR 8,500'), findsOneWidget);
    // The backend shares the customer's number once the job starts; the app keeps it private.
    expect(find.text('03001112222'), findsNothing);
    expect(find.text(AppStrings.phonePrivate), findsOneWidget);

    await tapText(tester, WorkshopStrings.recordPayment);
    await fill(tester, WorkshopStrings.amount, '3000');
    await tapText(tester, WorkshopStrings.save);
    await play(tester);
    final payment = _calls(app, 'POST', '/jobs/88/payments').single.data as Map;
    expect(payment, {'kind': 'advance', 'amount': 3000});

    await tapText(tester, WorkshopStrings.markReady);
    expect(find.text(WorkshopStrings.markReadyTitle), findsOneWidget);
    await tapText(tester, WorkshopStrings.markReady);
    await play(tester);
    expect(_calls(app, 'POST', '/jobs/88/ready'), hasLength(1));
  });

  testWidgets('manage services: tick a category and save', (tester) async {
    final app = await _openWorkshop(tester);
    await tapText(tester, WorkshopStrings.manageServices);
    expect(find.text(WorkshopStrings.servicesTitle), findsOneWidget);
    expect(find.text('Benches and tables from reclaimed timber.'), findsOneWidget);
    await tapText(tester, 'Home Décor');
    // The newly ticked service's price field is the last one.
    final price = find.descendant(
      of: find
          .ancestor(
            of: find.text(WorkshopStrings.startingPrice).last,
            matching: find.byType(Column),
          )
          .first,
      matching: find.byType(EditableText),
    );
    await tester.ensureVisible(price);
    await tester.enterText(price, '1500');
    await tapText(tester, WorkshopStrings.saveChanges);
    await play(tester);
    final sent = _calls(app, 'PUT', '/craftsmen/me/services').single.data as Map;
    final titles = [for (final s in sent['services'] as List) (s as Map)['title']];
    expect(titles, ['Furniture', 'Home Décor']);
    expect(((sent['services'] as List)[1] as Map)['base_price'], 1500);
    expect(find.text(WorkshopStrings.servicesSaved), findsOneWidget);
  });

  testWidgets('portfolio: review states and delete', (tester) async {
    final app = await _openWorkshop(tester);
    await tapText(tester, WorkshopStrings.myPortfolio);
    expect(find.text('Timber Planter'), findsOneWidget);
    expect(find.text(WorkshopStrings.pendingReview), findsOneWidget);
    await tapOn(tester, find.byTooltip(WorkshopStrings.projectOptions).first);
    await tapText(tester, WorkshopStrings.delete);
    expect(find.text(WorkshopStrings.deleteTitle), findsOneWidget);
    await tapText(tester, WorkshopStrings.deleteProject);
    await play(tester);
    expect(_calls(app, 'DELETE', '/craftsmen/me/portfolio/1'), hasLength(1));
  });

  testWidgets('products: edit and save changes', (tester) async {
    final app = await _openWorkshop(tester);
    await tapText(tester, WorkshopStrings.myProducts);
    expect(find.text(WorkshopStrings.productsTitle), findsOneWidget);
    expect(find.text('Furniture · 2 items ready'), findsOneWidget);
    await tapText(tester, SellerStrings.edit);
    await play(tester);
    expect(find.text(WorkshopStrings.editProduct), findsOneWidget);
    expect(find.text('120'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(WorkshopStrings.price),
      200,
      scrollable: find.descendant(of: find.byType(Form), matching: find.byType(Scrollable)).first,
    );
    await fill(tester, WorkshopStrings.price, '9000');
    await tapText(tester, WorkshopStrings.preview);
    expect(find.text('120 × 35 × 45 cm · 2 items ready'), findsOneWidget);
    await tapText(tester, SellerStrings.saveChanges);
    await play(tester);
    final sent = _calls(app, 'PUT', '/products/3').single.data as Map;
    expect(sent['price'], 9000);
    expect(sent['length_mm'], 1200);
  });

  testWidgets('craftsman screens fit a small phone', (tester) async {
    await _openWorkshop(tester, size: const Size(320, 640));
    await tapOn(tester, find.text(WorkshopStrings.viewRequest).first);
    await tapText(tester, WorkshopStrings.submitQuote);
    await tester.pageBack();
    await play(tester);
    await tester.pageBack();
    await play(tester);
    await tester.scrollUntilVisible(
      find.text(WorkshopStrings.myPortfolio),
      -200,
      scrollable: find
          .descendant(of: find.byType(WorkshopScreen), matching: find.byType(Scrollable))
          .first,
    );
    await tapText(tester, WorkshopStrings.myPortfolio);
    await tester.pageBack();
    await play(tester);
    await tapText(tester, WorkshopStrings.myProducts);
    expect(tester.takeException(), isNull);
  });

  testWidgets('insights: earnings, statement, period choice and statement download', (
    tester,
  ) async {
    final shared = <DownloadedFile>[];
    final app = await _openWorkshop(
      tester,
      overrides: [shareFileProvider.overrideWithValue((file) async => shared.add(file))],
    );
    await tapText(tester, InsightsStrings.open);
    expect(find.text(InsightsStrings.title), findsOneWidget);
    expect(find.text('PKR 1,800'), findsWidgets);
    expect(find.text('PKR 200'), findsOneWidget);
    expect(find.text(InsightsStrings.up('50%')), findsOneWidget);
    expect(find.text(InsightsStrings.rightNow), findsOneWidget);
    final calls = app.backend.requests.where((r) => r.path == '/craftsmen/me/insights');
    expect(calls.last.queryParameters['start'], isNotNull);
    await tapText(tester, InsightsStrings.ranges[1]);
    final now = DateTime.now();
    expect(
      app.backend.requests
          .where((r) => r.path == '/craftsmen/me/insights')
          .last
          .queryParameters['start'],
      isoDay(DateTime(now.year, now.month - 1)),
    );

    await tester.scrollUntilVisible(
      find.text('Reclaimed Wood Bench'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Job #88, 2 Jun 2026'), findsOneWidget);
    expect(find.text('Teak Planks'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(InsightsStrings.collect(4500)),
      200,
      scrollable: find.byType(Scrollable).last,
    );

    await tester.scrollUntilVisible(
      find.text(InsightsStrings.downloadStatement),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tapOn(tester, find.text(InsightsStrings.downloadStatement));
    await tapText(tester, InsightsStrings.pdf);
    final download = app.backend.requests.lastWhere(
      (r) => r.path == '/craftsmen/me/insights/statement',
    );
    expect(download.queryParameters['format'], 'pdf');
    expect(shared, hasLength(1));
    expect(tester.takeException(), isNull);
  });
}
