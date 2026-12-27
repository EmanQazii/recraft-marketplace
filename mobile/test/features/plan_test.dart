import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/features/plan/plan_strings.dart';
import 'package:recraft/features/plan/presentation/plan_home_screen.dart';
import 'package:recraft/features/plan/presentation/widgets/project_cards.dart';
import 'package:recraft/features/purchasing/purchasing_strings.dart';
import 'package:recraft/features/shell/shell_strings.dart';

import '../support/test_app.dart';

Future<TestApp> _openPlan(WidgetTester tester, {Size size = phone}) async {
  useScreen(tester, size);
  final app = await TestApp.create(signedIn: true, stored: onboarded('findMaterials'));
  await launch(tester, app);
  await tapText(tester, ShellStrings.plan);
  await play(tester);
  return app;
}

/// From Plan Home: open the bench idea, check materials and continue (which saves the plan).
Future<void> _planBench(WidgetTester tester) async {
  await tester.scrollUntilVisible(
    find.text(PlanStrings.ideasForYou),
    200,
    scrollable: find
        .descendant(of: find.byType(PlanHomeScreen), matching: find.byType(Scrollable))
        .first,
  );
  await play(tester);
  await tapOn(tester, find.widgetWithText(ProjectIdeaCard, 'Reclaimed Wood Bench').first);
  expect(find.text('Intermediate · 3.5 hrs'), findsOneWidget);
  await tapText(tester, PlanStrings.checkAvailability);
  await play(tester);
  expect(find.text('Partially Available'), findsOneWidget);
  expect(find.text('Reclaimed Timber'), findsOneWidget);
  await tapText(tester, PlanStrings.continueToOptions);
  await play(tester);
  expect(find.text(PlanStrings.savedToProjects), findsOneWidget);
}

Iterable<Map<dynamic, dynamic>> _posts(TestApp app, String path) => app.backend.requests
    .where((r) => r.method == 'POST' && r.path == path)
    .map((r) => r.data as Map<dynamic, dynamic>);

void main() {
  testWidgets('plan home lists saved projects and ideas', (tester) async {
    await _openPlan(tester);
    expect(find.text(PlanStrings.startTitle), findsOneWidget);
    expect(find.text(PlanStrings.myProjects), findsOneWidget);
    expect(find.text('Saved'), findsOneWidget);
    expect(find.text(PlanStrings.continueLabel), findsOneWidget);
    expect(find.textContaining('1 matching material · 1 missing'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text(PlanStrings.quickToMake),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Teak Wall Shelf'), findsOneWidget);
  });

  testWidgets('make it myself: matched listings go to Selected Items', (tester) async {
    final app = await _openPlan(tester);
    await _planBench(tester);

    final saved = _posts(app, '/plans').single;
    expect(saved['template_slug'], 'reclaimed-bench');
    expect(saved['params'], {'L': 800, 'H': 450});

    await tapText(tester, PlanStrings.selectMaterials);
    expect(find.text(PlanStrings.lotsSelected(0)), findsOneWidget);
    await tapText(tester, PlanStrings.select);
    expect(find.text(PlanStrings.lotsSelected(2)), findsOneWidget);
    expect(find.text('PKR 500'), findsWidgets);
    await tapText(tester, PlanStrings.reviewSelected);

    expect(find.text(PurchasingStrings.selectedItems), findsOneWidget);
    expect(find.text('Reclaimed Timber'), findsOneWidget);
  });

  testWidgets('get it made: invite a craftsman, send, compare and choose a quote', (tester) async {
    final app = await _openPlan(tester);
    await _planBench(tester);

    await tapText(tester, PlanStrings.chooseCraftsmen);
    expect(find.text('Ustad Rafiq'), findsOneWidget);
    expect(find.text(PlanStrings.chosen(0)), findsOneWidget);
    await tapText(tester, PlanStrings.select);
    expect(find.text(PlanStrings.chosen(1)), findsOneWidget);
    await tapText(tester, PlanStrings.continueToRequest);

    await tester.scrollUntilVisible(
      find.text('Available: Primary boards'),
      200,
      scrollable: pageScrollable,
    );
    expect(find.text('Available: Primary boards'), findsOneWidget);
    expect(find.text('Missing: Support stock'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('A mix of both'), 200, scrollable: pageScrollable);
    await tapText(tester, 'A mix of both');
    await fill(tester, PlanStrings.notes, 'Dark finish please.');
    await fill(tester, PlanStrings.budget, '9000');
    await tapText(tester, PlanStrings.sendRequest);
    await play(tester, const Duration(seconds: 2));

    final sent = _posts(app, '/requests').single;
    expect(sent['request_type'], 'template');
    expect(sent['plan_id'], 32);
    expect(sent['craftsman_ids'], [9]);
    expect(sent['material_mode'], 'mixed');
    expect(sent['description'], 'Dark finish please.');
    expect(sent['budget'], 9000);

    expect(find.text(PlanStrings.quotesTitle), findsOneWidget);
    expect(find.text('PKR 8,500'), findsOneWidget);
    expect(find.text(PlanStrings.awaiting), findsOneWidget);

    await tapText(tester, PlanStrings.viewQuote);
    expect(find.text('Can use deodar for the legs.'), findsOneWidget);
    await tester.tapAt(const Offset(200, 100));
    await play(tester);

    await tapOn(tester, find.widgetWithText(FilledButton, PlanStrings.chooseQuote));
    expect(find.text(PlanStrings.confirmTitle), findsOneWidget);
    await tapText(tester, PlanStrings.chooseQuote);
    await play(tester);
    expect(app.backend.requests.where((r) => r.path == '/quotes/601/accept'), hasLength(1));
    expect(find.text(PlanStrings.acceptedTitle), findsOneWidget);
  });

  testWidgets('get it made: post a public job for craftsmen nearby', (tester) async {
    final app = await _openPlan(tester);
    await _planBench(tester);

    await tapText(tester, PlanStrings.postPublicJob);
    expect(find.text(PlanStrings.publicJobTitle), findsOneWidget);
    expect(find.text(PlanStrings.selectedCraftsmen), findsNothing);
    await tester.scrollUntilVisible(
      find.text(PurchasingStrings.chooseCity),
      200,
      scrollable: pageScrollable,
    );
    await tapText(tester, PurchasingStrings.chooseCity);
    await tester.enterText(find.byType(EditableText).last, 'Multan');
    await play(tester);
    await tapOn(tester, find.text('Multan').last);
    await tester.scrollUntilVisible(
      find.text(PlanStrings.publicFootnote),
      200,
      scrollable: pageScrollable,
    );
    await tapText(tester, PlanStrings.postJob);
    await play(tester, const Duration(seconds: 2));

    final sent = _posts(app, '/requests').single;
    expect(sent['visibility'], 'open');
    expect(sent['craftsman_ids'], isEmpty);
    expect(sent['plan_id'], 32);
    expect(find.text(PlanStrings.quotesTitle), findsOneWidget);
  });

  testWidgets('continue picks a saved project up on Material Matching', (tester) async {
    final app = await _openPlan(tester);
    await tapText(tester, PlanStrings.continueLabel);
    await play(tester);
    expect(app.backend.requests.any((r) => r.path == '/plans/31'), isTrue);
    expect(find.text(PlanStrings.matchingTitle), findsOneWidget);
    expect(find.text('80 × 45 cm'), findsOneWidget);
  });

  testWidgets('an open request can be cancelled', (tester) async {
    final app = await _openPlan(tester);
    await _planBench(tester);
    await tapText(tester, PlanStrings.chooseCraftsmen);
    await tapText(tester, PlanStrings.select);
    await tapText(tester, PlanStrings.continueToRequest);
    await tapText(tester, PlanStrings.sendRequest);
    await play(tester, const Duration(seconds: 2));

    await tapText(tester, PlanStrings.cancelRequest);
    expect(find.text(PlanStrings.cancelTitle), findsOneWidget);
    await tapText(tester, PlanStrings.cancelRequest);
    expect(app.backend.requests.where((r) => r.path == '/requests/77/cancel'), hasLength(1));
  });

  testWidgets('the flow fits a small phone', (tester) async {
    await _openPlan(tester, size: const Size(320, 640));
    await _planBench(tester);
    await tapText(tester, PlanStrings.selectMaterials);
    await tapText(tester, PlanStrings.select);
    await tester.pageBack();
    await play(tester);
    await tapText(tester, PlanStrings.chooseCraftsmen);
    await tapText(tester, PlanStrings.select);
    await tapText(tester, PlanStrings.continueToRequest);
    expect(tester.takeException(), isNull);
  });
}
