import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../../core/widgets/surfaces/textures.dart';
import '../../../core/widgets/surfaces/wood.dart';
import '../../explore/presentation/widgets/async_parts.dart';
import '../../shell/presentation/widgets/brand_header_row.dart';
import '../application/plan_providers.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';
import '../plan_strings.dart';
import 'resume_plan.dart';
import 'widgets/plan_navigation.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Plan Home" (24:139), in the workshop look: search, "Start a New Plan" on
/// a light-oak workbench, the buyer's saved projects with stage filters, and two carousels of
/// ideas standing on wooden shelves (one on a grain band, one on a pegboard). "Discover Project Ideas" is the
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

    Widget padded(Widget child) => Padding(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
      child: child,
    );

    final sections = <Widget>[
      padded(const BrandHeaderRow()),
      const SizedBox(height: 10),
      padded(
        SearchField(
          hint: PlanStrings.searchHint,
          onTap: () => context.browseProjects(search: true),
        ),
      ),
      const SizedBox(height: AppSpacing.md),
      padded(const _StartCard()),
      padded(const _MyProjects()),
      const SizedBox(height: AppSpacing.md),
      _IdeaCarousel(
        title: PlanStrings.ideasForYou,
        provider: projectIdeasProvider,
        shelf: _Shelf.grain,
      ),
      _IdeaCarousel(
        title: PlanStrings.quickToMake,
        provider: quickProjectsProvider,
        shelf: _Shelf.pegboard,
      ),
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
            padding: const EdgeInsets.only(top: 14),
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

/// Figma "Start a New Plan", as a light-oak workbench: the call to action in dark timber
/// letters with the hand plane resting on a cream disc.
class _StartCard extends StatelessWidget {
  const _StartCard();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final radius = BorderRadius.circular(AppRadii.card);
    return DecoratedBox(
      decoration: BoxDecoration(borderRadius: radius, boxShadow: AppShadows.raised),
      child: WoodSurface(
        cut: WoodCut.band,
        seed: 11,
        borderRadius: radius,
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          PlanStrings.startTitle,
                          style: type.title.copyWith(color: palette.burnt),
                        ),
                        const SizedBox(height: AppSpacing.xs),
                        Text(
                          PlanStrings.startBody,
                          style: type.bodySmall.copyWith(color: palette.burnt),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  IdleMotion(
                    bob: 0,
                    swayDegrees: 3,
                    child: Container(
                      width: 72,
                      height: 72,
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: palette.sheet.withValues(alpha: 0.92),
                        shape: BoxShape.circle,
                        boxShadow: const [
                          BoxShadow(color: Color(0x335A3A1E), blurRadius: 6, offset: Offset(0, 2)),
                        ],
                      ),
                      child: SvgPicture.asset(AppAssets.handPlane, fit: BoxFit.contain),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              AppButton.primary(
                label: PlanStrings.startPlanning,
                onPressed: context.browseProjects,
              ),
            ],
          ),
        ),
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
          leading: SvgPicture.asset(AppAssets.tallOffcut, width: 22, height: 22),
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

/// The backdrop an idea carousel stands in.
enum _Shelf { grain, pegboard }

/// A titled horizontal row of project ideas on a textured band, the cards standing on a
/// wooden shelf plank. Hidden when there are none.
class _IdeaCarousel extends ConsumerWidget {
  const _IdeaCarousel({required this.title, required this.provider, required this.shelf});

  final String title;
  final FutureProvider<List<ProjectCard>> provider;
  final _Shelf shelf;

  static const _width = 175.0;
  static const _height = 196.0;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final ideas = ref.watch(provider);
    final Widget row = switch (ideas) {
      AsyncData(:final value) => ListView.separated(
        scrollDirection: Axis.horizontal,
        clipBehavior: Clip.none,
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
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
      _ => Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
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
    if (hidden) return const SizedBox.shrink();
    final (color, texture, ink, art) = switch (shelf) {
      _Shelf.grain => (
        palette.timberTint,
        SurfaceTexture.grain,
        palette.timber,
        AppAssets.furniture,
      ),
      _Shelf.pegboard => (
        palette.selection,
        SurfaceTexture.pegboard,
        palette.primary,
        AppAssets.handPlane,
      ),
    };
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.md),
      child: TexturedFill(
        color: color,
        texture: texture,
        ink: ink,
        strength: 0.8,
        child: Padding(
          padding: const EdgeInsets.only(top: 4, bottom: 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
                child: PlanHeading(
                  title,
                  top: 12,
                  leading: IdleMotion(
                    bob: 0,
                    swayDegrees: 4,
                    child: SvgPicture.asset(art, width: 24, height: 24),
                  ),
                ),
              ),
              SizedBox(height: _height, child: row),
              const _ShelfPlank(),
            ],
          ),
        ),
      ),
    );
  }
}

/// The plank the idea cards stand on: a strip of wood with a lip of shadow under it.
class _ShelfPlank extends StatelessWidget {
  const _ShelfPlank();

  @override
  Widget build(BuildContext context) {
    final radius = BorderRadius.circular(4);
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 2, 12, 0),
      child: DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: radius,
          boxShadow: const [
            BoxShadow(color: Color(0x405A3A1E), blurRadius: 6, offset: Offset(0, 4)),
          ],
        ),
        child: WoodSurface(
          cut: WoodCut.chip,
          seed: 5,
          borderRadius: radius,
          child: const SizedBox(height: 12, width: double.infinity),
        ),
      ),
    );
  }
}
