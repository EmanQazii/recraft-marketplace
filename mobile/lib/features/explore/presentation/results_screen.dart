import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../application/explore_providers.dart';
import '../domain/search_query.dart';
import '../explore_strings.dart';
import 'widgets/explore_navigation.dart';
import 'widgets/filter_sheet.dart';
import 'widgets/marketplace_tone.dart';
import 'widgets/results.dart';
import 'widgets/sort_sheet.dart';

/// Figma "Material Category Results" and "Product Category Results" (166:444, 166:450),
/// also used for plain search: material-type chips (material categories only), search,
/// count with Sort and Filter, and every result. Typing searches after a short pause.
class ResultsScreen extends ConsumerStatefulWidget {
  const ResultsScreen({super.key, required this.args});

  final SearchArgs args;

  @override
  ConsumerState<ResultsScreen> createState() => _ResultsScreenState();
}

class _ResultsScreenState extends ConsumerState<ResultsScreen> {
  late SearchQuery _query = widget.args.query;
  late final _text = TextEditingController(text: _query.text);
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    if (widget.args.openFilters) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _openFilters());
    }
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _text.dispose();
    super.dispose();
  }

  void _setQuery(SearchQuery query) {
    if (query != _query) setState(() => _query = query);
  }

  void _onTyping(String text) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      _setQuery(_query.copyWith(text: () => text.trim().isEmpty ? null : text.trim()));
    });
  }

  Future<void> _openFilters() async {
    final next = await showFilterSheet(context, _query);
    if (next != null) _setQuery(next);
  }

  Future<void> _openSort() async {
    final sort = await showSortSheet(context, _query);
    if (sort != null) _setQuery(_query.copyWith(sort: sort));
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final results = ref.results(_query);
    final total = results.value?.total;

    return Scaffold(
      appBar: AppHeaderBar(title: widget.args.title),
      body: LoadMoreListener(
        onEnd: () => ref.loadMore(_query),
        child: RefreshIndicator(
          color: palette.primary,
          backgroundColor: palette.field,
          onRefresh: () => ref.reload(_query),
          child: CustomScrollView(
            slivers: [
              if (_query.kind == ExploreKind.materials && _query.category != null)
                SliverToBoxAdapter(
                  child: _TypeChips(query: _query, onChanged: _setQuery),
                ),
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.pageGutter,
                  AppSpacing.sm,
                  AppSpacing.pageGutter,
                  AppSpacing.sm,
                ),
                sliver: SliverToBoxAdapter(
                  child: Column(
                    children: [
                      SearchField(
                        hint: ExploreStrings.searchHint(_query.kind),
                        controller: _text,
                        autofocus: widget.args.query.category == null && !widget.args.openFilters,
                        onSubmitted: (text) {
                          _debounce?.cancel();
                          _setQuery(
                            _query.copyWith(text: () => text.trim().isEmpty ? null : text.trim()),
                          );
                        },
                        onChanged: _onTyping,
                        onFilter: _openFilters,
                        activeFilters: _query.activeFilters,
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      Row(
                        children: [
                          Expanded(
                            child: AnimatedSwitcher(
                              duration: AppMotion.fast,
                              layoutBuilder: (current, previous) => Stack(
                                alignment: Alignment.centerLeft,
                                children: [...previous, ?current],
                              ),
                              child: Text(
                                total == null ? '' : ExploreStrings.count(_query.kind, total),
                                key: ValueKey(total),
                                style: type.label.copyWith(fontSize: 13, color: palette.textSubtle),
                              ),
                            ),
                          ),
                          _ToolbarButton(
                            label: _query.sort == SortOption.bestMatch
                                ? ExploreStrings.sort
                                : _query.sort.label,
                            icon: AppAssets.iconChevronDown,
                            onTap: _openSort,
                          ),
                          const SizedBox(width: AppSpacing.xs),
                          _ToolbarButton(
                            label: _query.activeFilters == 0
                                ? ExploreStrings.filter
                                : '${ExploreStrings.filter} · ${_query.activeFilters}',
                            icon: AppAssets.iconSliders,
                            onTap: _openFilters,
                            highlighted: _query.activeFilters > 0,
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              ResultsSliver(
                query: _query,
                onClearFilters: () => _setQuery(_query.withoutFilters()),
              ),
              const SliverToBoxAdapter(child: SizedBox(height: AppSpacing.lg)),
            ],
          ),
        ),
      ),
    );
  }
}

/// "All · Pine · Fir · …": the material types of the category.
class _TypeChips extends ConsumerWidget {
  const _TypeChips({required this.query, required this.onChanged});

  final SearchQuery query;
  final ValueChanged<SearchQuery> onChanged;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final categories = ref.watch(materialCategoriesProvider).value ?? const [];
    final types = [
      for (final c in categories)
        if (c.slug == query.category) ...c.types,
    ];
    if (types.isEmpty) return const SizedBox(height: AppSpacing.xs);
    return SizedBox(
      height: 60,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 14, AppSpacing.pageGutter, 2),
        itemCount: types.length + 1,
        separatorBuilder: (_, _) => const SizedBox(width: AppSpacing.xs),
        itemBuilder: (context, i) {
          final type = i == 0 ? null : types[i - 1];
          return Entrance(
            delay: AppMotion.staggered(i),
            offset: const Offset(16, 0),
            child: ChoicePill(
              tone: ExploreKind.materials.chipTone,
              label: type?.name ?? ExploreStrings.all,
              selected: query.typeId == type?.id,
              onTap: () => onChanged(query.copyWith(typeId: () => type?.id)),
            ),
          );
        },
      ),
    );
  }
}

class _ToolbarButton extends StatelessWidget {
  const _ToolbarButton({
    required this.label,
    required this.icon,
    required this.onTap,
    this.highlighted = false,
  });

  final String label;
  final String icon;
  final VoidCallback onTap;
  final bool highlighted;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final foreground = highlighted ? palette.onPrimary : palette.textStrong;
    return PressScale(
      child: Material(
        color: highlighted ? palette.primaryDeep : palette.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        shadowColor: const Color(0x33302F26),
        elevation: highlighted ? 0 : 1,
        child: InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(label, style: context.type.label.copyWith(fontSize: 13, color: foreground)),
                const SizedBox(width: 6),
                AppIcon(icon, size: 16, color: foreground),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
