import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/features/explore/domain/search_query.dart';
import 'package:recraft/features/explore/explore_strings.dart';
import 'package:recraft/features/explore/presentation/widgets/detail_parts.dart';
import 'package:recraft/features/saved/presentation/save_button.dart';

import '../support/test_app.dart';

Future<TestApp> _openExplore(WidgetTester tester, {Size size = phone}) async {
  useScreen(tester, size);
  final app = await TestApp.create(signedIn: true, stored: onboarded('findMaterials'));
  await launch(tester, app);
  return app;
}

Finder _visible(String text) => find.text(text).hitTestable();

void main() {
  testWidgets('explore shows categories, recent materials and all materials', (tester) async {
    final app = await _openExplore(tester);

    expect(_visible('Material Categories'), findsOneWidget);
    expect(_visible('Solid Wood'), findsOneWidget);
    expect(find.text('Fir Wood Offcuts'), findsWidgets);
    final searches = app.backend.requests.where((r) => r.path == '/listings').toList();
    expect(searches.map((r) => r.queryParameters['sort']), containsAll(['newest', 'best_match']));
  });

  testWidgets('switching to products and craftsmen loads their data', (tester) async {
    await _openExplore(tester);

    await tapText(tester, 'Products');
    expect(_visible('Product Categories'), findsOneWidget);
    expect(find.text('Reclaimed Wood Bench'), findsWidgets);

    await tapText(tester, 'Craftsmen');
    expect(_visible('Craftsman Categories'), findsOneWidget);
    expect(find.text('Ustad Rafiq'), findsWidgets);
  });

  testWidgets('a category opens its results; type chips and filters reach the backend', (
    tester,
  ) async {
    final app = await _openExplore(tester);

    await tapText(tester, 'Solid Wood');
    expect(_visible(ExploreStrings.count(ExploreKind.materials, 2)), findsOneWidget);
    expect(app.backend.requests.last.queryParameters['category'], 'solid-wood');

    await tapText(tester, 'Sheesham');
    expect(app.backend.requests.last.queryParameters['material_type_id'], 12);

    await tapOn(tester, find.text(ExploreStrings.filter).hitTestable());
    await tapText(tester, 'Used');
    await tapText(tester, ExploreStrings.deliveryOnly);
    await tapText(tester, ExploreStrings.showResults);

    final params = app.backend.requests.last.queryParameters;
    expect(params['grade'], ['C']);
    expect(params['delivery_available'], 'true');
    expect(_visible('${ExploreStrings.filter} · 2'), findsOneWidget);
  });

  testWidgets('a listing opens its details and can be saved', (tester) async {
    final app = await _openExplore(tester);

    await tapOn(tester, find.text('Fir Wood Offcuts').hitTestable().first);
    expect(_visible(ExploreStrings.materialDetails), findsOneWidget);
    expect(
      find.descendant(of: find.byType(FactTiles), matching: find.text('18 × 6 × 2 in')),
      findsOneWidget,
    );
    await tester.scrollUntilVisible(
      find.text('Multan Timber Yard'),
      200,
      scrollable: find
          .descendant(of: find.byType(ListView).last, matching: find.byType(Scrollable))
          .first,
    );
    expect(find.text('Multan Timber Yard'), findsOneWidget);
    expect(find.text(ExploreStrings.deliversToYou), findsOneWidget);

    await tapOn(tester, find.byType(SaveButton).hitTestable().first);
    expect(
      app.backend.requests.any((r) => r.method == 'POST' && r.path == '/saved/listing/1'),
      isTrue,
    );
    expect(find.byIcon(Icons.favorite_rounded), findsWidgets);
  });

  testWidgets('explore and a detail page fit a small phone', (tester) async {
    await _openExplore(tester, size: const Size(320, 568));
    expect(tester.takeException(), isNull);
    // On a small phone the first listing starts below the fold.
    await tester.ensureVisible(find.text('Fir Wood Offcuts').first);
    await tester.pump();
    await tapOn(tester, find.text('Fir Wood Offcuts').hitTestable().first);
    expect(tester.takeException(), isNull);
  });
}
