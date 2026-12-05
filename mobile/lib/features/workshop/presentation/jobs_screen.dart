import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../explore/explore_strings.dart';
import '../application/workshop_providers.dart';
import '../domain/job.dart';
import '../workshop_strings.dart';
import 'widgets/workshop_cards.dart';

/// Figma "ReCraft · Active Jobs" (187:2468): the craftsman's commission jobs
/// (`GET /jobs?role=crafting`), All / In Progress / Done.
class JobsScreen extends ConsumerStatefulWidget {
  const JobsScreen({super.key});

  @override
  ConsumerState<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends ConsumerState<JobsScreen> {
  JobFilter _filter = JobFilter.all;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final jobs = ref.watch(workshopJobsProvider(_filter));
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.xs,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );
    final Widget body = switch (jobs) {
      AsyncData(:final value) when value.isEmpty => ListView(
        children: const [
          SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.handyman_outlined,
            title: WorkshopStrings.noJobsTitle,
            message: WorkshopStrings.noJobsBody,
          ),
        ],
      ),
      AsyncData(:final value) => ListView.separated(
        padding: padding,
        itemCount: value.length,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (context, i) => Entrance(
          key: ValueKey(value[i].id),
          delay: AppMotion.staggered(i.clamp(0, 6)),
          child: JobCard(
            job: value[i],
            onTap: () => context.push(AppRoutes.workshopJob(value[i].id)),
          ),
        ),
      ),
      AsyncError(:final error) => ListView(
        children: [
          const SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.cloud_off_outlined,
            title: ExploreStrings.loadFailed,
            message: error is ApiException ? error.message : '',
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: () => ref.invalidate(workshopJobsProvider(_filter)),
            ),
          ),
        ],
      ),
      _ => ListView.separated(
        padding: padding,
        itemCount: 3,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (_, _) => const Skeleton(height: 140, radius: 16),
      ),
    };

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.jobsTitle),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.sm,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            child: SegmentedTabs(
              labels: WorkshopStrings.jobTabs,
              selected: _filter.index,
              onChanged: (i) => setState(() => _filter = JobFilter.values[i]),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => ref.refresh(workshopJobsProvider(_filter).future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(key: ValueKey(_filter), child: body),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
