import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/selection/choice_pill.dart';
import '../../domain/common.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';
import 'marketplace_tone.dart';

/// Figma "ReCraft · Filters" as a tall sheet: the filters that the kind's search endpoint
/// supports, as chips, with Reset and Show Results. Completes with the new query, or null
/// when dismissed.
Future<SearchQuery?> showFilterSheet(BuildContext context, SearchQuery query) {
  return showModalBottomSheet<SearchQuery>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => _FilterSheet(initial: query),
  );
}

class _FilterSheet extends StatefulWidget {
  const _FilterSheet({required this.initial});

  final SearchQuery initial;

  @override
  State<_FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends State<_FilterSheet> {
  late SearchQuery _query = widget.initial;

  void _set(SearchQuery query) => setState(() => _query = query);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final kind = _query.kind;

    Widget section(String title, List<Widget> chips) => Container(
      width: double.infinity,
      padding: const EdgeInsets.only(bottom: AppSpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.textStrong),
          ),
          const SizedBox(height: AppSpacing.xs),
          Wrap(spacing: AppSpacing.xs, runSpacing: AppSpacing.xs, children: chips),
        ],
      ),
    );

    Widget toggle(String label, bool on, SearchQuery Function(bool) change) =>
        ChoicePill(label: label, selected: on, tone: kind.chipTone, onTap: () => _set(change(!on)));

    final sections = [
      if (kind != ExploreKind.craftsmen)
        section(ExploreStrings.price, [
          for (final band in PriceBand.values)
            ChoicePill(
              tone: kind.chipTone,
              label: band.label,
              selected: _query.price == band,
              onTap: () => _set(_query.copyWith(price: band)),
            ),
        ]),
      if (kind == ExploreKind.materials)
        section(ExploreStrings.condition, [
          ChoicePill(
            tone: kind.chipTone,
            label: ExploreStrings.all,
            selected: _query.grades.isEmpty,
            onTap: () => _set(_query.copyWith(grades: const {})),
          ),
          for (final grade in Grade.values)
            ChoicePill(
              tone: kind.chipTone,
              label: grade.label,
              selected: _query.grades.contains(grade),
              onTap: () {
                final grades = {..._query.grades};
                if (!grades.remove(grade)) grades.add(grade);
                _set(_query.copyWith(grades: grades));
              },
            ),
        ]),
      if (kind == ExploreKind.craftsmen)
        section(ExploreStrings.rating, [
          for (final min in const [null, 3.0, 4.0, 4.5])
            ChoicePill(
              tone: kind.chipTone,
              label: min == null ? ExploreStrings.anyRating : ExploreStrings.ratingAtLeast(min),
              selected: _query.minRating == min,
              onTap: () => _set(_query.copyWith(minRating: () => min)),
            ),
        ]),
      section(ExploreStrings.availability, [
        if (kind == ExploreKind.craftsmen)
          toggle(
            ExploreStrings.availableOnly,
            _query.availableOnly,
            (v) => _query.copyWith(availableOnly: v),
          )
        else ...[
          toggle(
            ExploreStrings.deliveryOnly,
            _query.deliveryOnly,
            (v) => _query.copyWith(deliveryOnly: v),
          ),
          toggle(
            ExploreStrings.includeSoldOut,
            _query.includeSoldOut,
            (v) => _query.copyWith(includeSoldOut: v),
          ),
        ],
        if (kind == ExploreKind.products)
          toggle(
            ExploreStrings.reclaimedOnly,
            _query.reclaimedOnly,
            (v) => _query.copyWith(reclaimedOnly: v),
          ),
      ]),
    ];

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          0,
          AppSpacing.pageGutter,
          AppSpacing.md,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    ExploreStrings.filters,
                    style: type.headline.copyWith(color: palette.textStrong),
                  ),
                ),
                TextButton(
                  onPressed: _query.activeFilters == 0 ? null : () => _set(_query.withoutFilters()),
                  style: TextButton.styleFrom(foregroundColor: palette.accent),
                  child: const Text(ExploreStrings.reset),
                ),
              ],
            ),
            const SizedBox(height: AppSpacing.sm),
            Flexible(
              child: SingleChildScrollView(child: Column(children: sections)),
            ),
            const SizedBox(height: AppSpacing.xs),
            AppButton.primary(
              label: ExploreStrings.showResults,
              onPressed: () => Navigator.pop(context, _query),
            ),
          ],
        ),
      ),
    );
  }
}
