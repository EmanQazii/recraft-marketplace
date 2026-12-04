import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/selection/selection_mark.dart';
import '../../domain/search_query.dart';
import '../../explore_strings.dart';

/// Lets the user pick how results are ordered. Completes with the choice, or null.
Future<SortOption?> showSortSheet(BuildContext context, SearchQuery query) {
  return showModalBottomSheet<SortOption>(
    context: context,
    useRootNavigator: true,
    builder: (context) {
      final palette = context.palette;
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
              Text(
                ExploreStrings.sortBy,
                style: context.type.headline.copyWith(color: palette.textStrong),
              ),
              const SizedBox(height: AppSpacing.xs),
              for (final option in query.kind.sorts)
                InkWell(
                  borderRadius: BorderRadius.circular(AppRadii.field),
                  onTap: () => Navigator.pop(context, option),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 4),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            option.label,
                            style: context.type.body.copyWith(color: palette.textStrong),
                          ),
                        ),
                        SelectionMark(selected: option == query.sort, shape: SelectionShape.circle),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
      );
    },
  );
}
