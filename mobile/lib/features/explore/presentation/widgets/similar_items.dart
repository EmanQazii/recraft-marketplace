import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'detail_parts.dart';
import 'results.dart';

/// "More Like This": other results of [query], without the item on screen. Hidden when
/// there is nothing else.
class SimilarItems extends ConsumerWidget {
  const SimilarItems({super.key, required this.query, required this.excludeId, required this.idOf});

  final SearchQuery query;
  final int excludeId;
  final int Function(Object item) idOf;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final items = [
      for (final item in ref.results(query).value?.items ?? const <Object>[])
        if (idOf(item) != excludeId) item,
    ].take(8).toList();
    if (items.isEmpty) return const SizedBox.shrink();
    final materials = query.kind == ExploreKind.materials;
    return DetailSection(
      title: ExploreStrings.moreLikeThis,
      divider: false,
      child: SimilarStrip(
        height: materials ? 126 : 238,
        width: materials ? 315 : 168,
        children: [for (final item in items) resultCard(context, item, carousel: true)],
      ),
    );
  }
}
