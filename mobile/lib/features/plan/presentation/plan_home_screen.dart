import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../explore/presentation/widgets/async_parts.dart';
import '../../shell/presentation/widgets/brand_header_row.dart';
import '../application/plan_providers.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';
import '../plan_strings.dart';
import 'resume_plan.dart';
import 'widgets/plan_navigation.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Plan Home" (24:139): search, "Start a New Plan", the buyer's saved
/// projects with stage filters, and two carousels of ideas. "Discover Project Ideas" is the
/// for-me ranking (buildable from nearby listings first); "Popular Projects" became "Quick to
/// Make" as the backend does not track popularity.
class PlanHomeScreen extends ConsumerWidget {
  const PlanHomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    Future<void> refresh() async {
      ref
        ..invalidate(myPlansProvider)
        ..invalidate(projectIdeasProvider)
        ..invalidate(quickProjectsProvider);
      await ref.read(myPlansProvider.future);
    }

    final sections = <Widget>[
      const BrandHeaderRow(),
      const SizedBox(height: 10),
      SearchField(hint: PlanStrings.searchHint, onTap: () => context.browseProjects(search: true)),
      const SizedBox(height: AppSpacing.md),
      const _StartCard(),
      const _MyProjects(),
      _IdeaCarousel(title: PlanStrings.ideasForYou, provider: projectIdeasProvider),
      _IdeaCarousel(title: PlanStrings.quickToMake, provider: quickProjectsProvider),
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: RefreshIndicator(
          color: context.palette.primary,
          backgroundColor: context.palette.field,
          onRefresh: refresh,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 14, AppSpacing.pageGutter, 0),
            children: [
              for (final (i, section) in sections.indexed)
                Entrance(delay: AppMotion.staggered(i ~/ 2), child: section),
            ],
          ),
        ),
      ),
    );
  }
}

/// Figma "Start a New Plan": the sand card with the main call to action.
class _StartCard extends StatelessWidget {
  const _StartCard();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: palette.sand,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: palette.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            PlanStrings.startTitle,
            style: type.headline.copyWith(fontSize: 25, color: palette.textStrong),
          ),
          const SizedBox(height: AppSpacing.xs),
          Text(PlanStrings.startBody, style: type.bodySmall.copyWith(color: palette.textStrong)),
          const SizedBox(height: 10),
          AppButton.primary(label: PlanStrings.startPlanning, onPressed: context.browseProjects),
        ],
      ),
    );
  }
}

/// Figma "My Projects": stage filters over the saved plans. Shows three until "See All".
class _MyProjects extends ConsumerStatefulWidget {
  const _MyProjects();

  @override
  ConsumerState<_MyProjects> createState() => _MyProjectsState();
}

class _MyProjectsState extends ConsumerState<_MyProjects> {
  ProjectStage? _stage;
  bool _all = false;

  static const _collapsed = 3;

  @override
  Widget build(BuildContext context) {
    final plans = ref.watch(myPlansProvider);
    return switch (plans) {
      AsyncData(:final value) when value.isEmpty => const SizedBox.shrink(),
      AsyncData(:final value) => _list(value),
      AsyncError(:final error) => Padding(
        padding: const EdgeInsets.only(top: AppSpacing.md),
        child: InlineError(error: error, onRetry: () => ref.invalidate(myPlansProvider)),
      ),
      _ => const Column(
        children: [PlanHeading(PlanStrings.myProjects), Skeleton(height: 120, radius: 16)],
      ),
    };
  }

  Widget _list(List<SavedPlanCard> plans) {
    final palette = context.palette;
    final stages = {for (final p in plans) p.stage}.toList()..sort((a, b) => a.index - b.index);
    final shown = plans.where((p) => _stage == null || p.stage == _stage).toList();
    final visible = _all ? shown : shown.take(_collapsed).toList();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        PlanHeading(
          PlanStrings.myProjects,
          trailing: shown.length > _collapsed
              ? TextButton(
                  onPressed: () => setState(() => _all = !_all),
                  style: TextButton.styleFrom(foregroundColor: palette.accent),
                  child: Text(_all ? 'Show Less' : 'See All'),
                )
              : null,
        ),
        if (stages.length > 1) ...[
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                for (final stage in [null, ...stages])
                  Padding(
                    padding: const EdgeInsets.only(right: 5),
                    child: ChoicePill(
                      label: stage?.label ?? PlanStrings.all,
                      selected: _stage == stage,
                      onTap: () => setState(() => _stage = stage),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
        AnimatedSize(
          duration: AppMotion.medium,
          curve: AppMotion.emphasized,
          alignment: Alignment.topCenter,
          child: Column(
            children: [
              if (visible.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: AppSpacing.md),
                  child: Text(
                    PlanStrings.noMatchingProjects,
                    style: context.type.bodySmall.copyWith(color: palette.textSubtle),
                  ),
                ),
              for (final (i, plan) in visible.indexed)
                Padding(
                  key: ValueKey(plan.id),
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Entrance(
                    delay: AppMotion.staggered(i % _collapsed),
                    child: MyProjectCard(
                      plan: plan,
                      onContinue: () => continuePlan(context, ref, plan),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

/// A titled horizontal row of project ideas. Hidden when there are none.
class _IdeaCarousel extends ConsumerWidget {
  const _IdeaCarousel({required this.title, required this.provider});

  final String title;
  final FutureProvider<List<ProjectCard>> provider;

  static const _width = 175.0;
  static const _height = 196.0;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final ideas = ref.watch(provider);
    final Widget body = switch (ideas) {
      AsyncData(:final value) when value.isEmpty => const SizedBox.shrink(),
      AsyncData(:final value) => SizedBox(
        height: _height,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          clipBehavior: Clip.none,
          itemCount: value.length,
          separatorBuilder: (_, _) => const SizedBox(width: 10),
          itemBuilder: (context, i) => Entrance(
            delay: AppMotion.staggered(i),
            offset: const Offset(32, 0),
            child: SizedBox(
              width: _width,
              child: ProjectIdeaCard(
                project: value[i],
                onTap: () => context.openProject(value[i].slug),
              ),
            ),
          ),
        ),
      ),
      AsyncError() => const SizedBox.shrink(),
      _ => SizedBox(
        height: _height,
        child: Row(
          children: [
            for (var i = 0; i < 2; i++) ...[
              if (i > 0) const SizedBox(width: 10),
              const Expanded(child: Skeleton(height: _height, radius: 16)),
            ],
          ],
        ),
      ),
    };
    final hidden = ideas.hasError || (ideas.value?.isEmpty ?? false);
    if (hidden) return body;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [PlanHeading(title), body],
    );
  }
}
