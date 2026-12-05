import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../explore/application/explore_providers.dart';
import '../../explore/presentation/widgets/async_parts.dart';
import '../application/plan_providers.dart';
import '../plan_strings.dart';
import 'widgets/plan_navigation.dart';
import 'widgets/project_cards.dart';

/// Every project idea, searchable and by category. Opened from "Search project ideas..."
/// and "Start Planning" on Plan Home (no Figma frame; built from the Explore results layout).
class ProjectBrowseScreen extends ConsumerStatefulWidget {
  const ProjectBrowseScreen({super.key, this.focusSearch = false});

  final bool focusSearch;

  @override
  ConsumerState<ProjectBrowseScreen> createState() => _ProjectBrowseScreenState();
}

class _ProjectBrowseScreenState extends ConsumerState<ProjectBrowseScreen> {
  final _text = TextEditingController();
  Timer? _debounce;
  String _query = '';
  String? _category;

  @override
  void dispose() {
    _debounce?.cancel();
    _text.dispose();
    super.dispose();
  }

  void _onChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () {
      if (mounted) setState(() => _query = value.trim());
    });
  }

  @override
  Widget build(BuildContext context) {
    final search = (query: _query, category: _category);
    final categories = ref.watch(skillsProvider).value ?? const [];
    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.browseTitle),
      body: CustomScrollView(
        slivers: [
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.md,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            sliver: SliverToBoxAdapter(
              child: SearchField(
                hint: PlanStrings.searchHint,
                controller: _text,
                autofocus: widget.focusSearch,
                onChanged: _onChanged,
                onSubmitted: (v) => setState(() => _query = v.trim()),
              ),
            ),
          ),
          if (categories.isNotEmpty)
            SliverToBoxAdapter(
              child: SizedBox(
                height: 36,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
                  children: [
                    for (final c in [null, ...categories])
                      Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: ChoicePill(
                          label: c?.name ?? PlanStrings.all,
                          selected: _category == c?.slug,
                          onTap: () => setState(() => _category = c?.slug),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.sm,
              AppSpacing.pageGutter,
              AppSpacing.lg,
            ),
            sliver: _Results(search: search),
          ),
        ],
      ),
    );
  }
}

class _Results extends ConsumerWidget {
  const _Results({required this.search});

  final ProjectSearch search;

  static const _grid = SliverGridDelegateWithFixedCrossAxisCount(
    crossAxisCount: 2,
    mainAxisSpacing: 12,
    crossAxisSpacing: 12,
    mainAxisExtent: 196,
  );

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return switch (ref.watch(projectSearchProvider(search))) {
      AsyncData(:final value) when value.items.isEmpty => const SliverToBoxAdapter(
        child: EmptyState(
          icon: Icons.search_off_rounded,
          title: PlanStrings.noResultsTitle,
          message: PlanStrings.noResultsBody,
        ),
      ),
      AsyncData(:final value) => SliverGrid.builder(
        gridDelegate: _grid,
        itemCount: value.items.length,
        itemBuilder: (context, i) {
          final card = ProjectIdeaCard(
            project: value.items[i],
            onTap: () => context.openProject(value.items[i].slug),
          );
          return i < 8 ? Entrance(delay: AppMotion.staggered(i), child: card) : card;
        },
      ),
      AsyncError(:final error) => SliverToBoxAdapter(
        child: InlineError(
          error: error,
          onRetry: () => ref.invalidate(projectSearchProvider(search)),
        ),
      ),
      _ => SliverGrid.builder(
        gridDelegate: _grid,
        itemCount: 4,
        itemBuilder: (_, _) => const Skeleton(height: 196, radius: 16),
      ),
    };
  }
}
