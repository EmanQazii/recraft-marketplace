import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/buttons/pill_action.dart';
import '../../../core/widgets/cards/stat_tile.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/layout/page_section_heading.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/application/capabilities_provider.dart';
import '../../insights/insights_strings.dart';
import '../application/workshop_providers.dart';
import '../domain/job.dart';
import '../domain/workshop_request.dart';
import '../workshop_strings.dart';
import 'widgets/workshop_cards.dart';

/// Figma "ReCraft · Craftsman Workspace" (187:2355): new quote requests and active jobs
/// with their counts, quick actions to services, portfolio and products, and the public
/// profile. Products are the craftsman's in the backend, so they are reached from here.
class WorkshopScreen extends ConsumerWidget {
  const WorkshopScreen({super.key});

  Future<void> _refresh(WidgetRef ref) async {
    ref
      ..refreshRequests()
      ..refreshJobs();
    await ref.read(workshopRequestsProvider.future);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final access = ref.watch(capabilitiesProvider).value?.craftsman;
    final active = access?.active ?? true;
    final requests = ref.watch(workshopRequestsProvider);
    final jobs = ref.watch(workshopJobsProvider(JobFilter.inProgress));
    final fresh = requests.value?.where(InvitationFilter.fresh.matches).toList();

    final sections = <Widget>[
      if (!active)
        Padding(
          padding: const EdgeInsets.only(top: AppSpacing.md),
          child: SurfaceCard(
            child: Text(
              WorkshopStrings.suspended,
              style: context.type.note.copyWith(color: palette.textStrong),
            ),
          ),
        ),
      const PageSectionHeading(WorkshopStrings.overview),
      Row(
        children: [
          Expanded(
            child: StatTile(
              count: fresh?.length,
              label: WorkshopStrings.newRequests,
              icon: Icons.inventory_2_outlined,
              onTap: () => context.push(AppRoutes.workshopRequests),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: StatTile(
              count: ref.watch(activeJobsCountProvider).value ?? jobs.value?.length,
              label: WorkshopStrings.activeJobs,
              icon: Icons.handyman_outlined,
              onTap: () => context.push(AppRoutes.workshopJobs),
            ),
          ),
        ],
      ),
      const PageSectionHeading(WorkshopStrings.quickActions),
      Row(
        children: [
          Expanded(
            child: PillAction(
              icon: Icons.design_services_outlined,
              label: WorkshopStrings.manageServices,
              onTap: () => context.push(AppRoutes.workshopServices),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: PillAction(
              icon: Icons.photo_library_outlined,
              label: WorkshopStrings.myPortfolio,
              onTap: () => context.push(AppRoutes.workshopPortfolio),
            ),
          ),
        ],
      ),
      const SizedBox(height: 10),
      Row(
        children: [
          Expanded(
            child: PillAction(
              icon: Icons.chair_outlined,
              label: WorkshopStrings.myProducts,
              onTap: () => context.push(AppRoutes.workshopProducts),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: PillAction(
              icon: Icons.insights_outlined,
              label: InsightsStrings.open,
              onTap: () => context.push(AppRoutes.workshopInsights),
            ),
          ),
        ],
      ),
      PageSectionHeading(
        WorkshopStrings.newQuoteRequests,
        action: WorkshopStrings.viewAll,
        onAction: () => context.push(AppRoutes.workshopRequests),
      ),
      ...switch (requests) {
        AsyncData() when fresh!.isEmpty => [
          const SurfaceCard(
            child: EmptyState(
              icon: Icons.inbox_outlined,
              title: WorkshopStrings.noNewRequestsTitle,
              message: WorkshopStrings.noNewRequestsBody,
            ),
          ),
        ],
        AsyncData() => [
          for (final r in fresh!.take(3))
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: WorkshopRequestCard(
                request: r,
                compact: true,
                onTap: () => context.push(AppRoutes.workshopRequest(r.id)),
              ),
            ),
        ],
        AsyncError() => const <Widget>[],
        _ => [const Skeleton(height: 110, radius: 16)],
      },
      PageSectionHeading(
        WorkshopStrings.activeJobs,
        action: WorkshopStrings.viewAll,
        onAction: () => context.push(AppRoutes.workshopJobs),
      ),
      ...switch (jobs) {
        AsyncData(:final value) when value.isEmpty => [
          const SurfaceCard(
            child: EmptyState(
              icon: Icons.handyman_outlined,
              title: WorkshopStrings.noJobsTitle,
              message: WorkshopStrings.noJobsBody,
            ),
          ),
        ],
        AsyncData(:final value) => [
          for (final j in value.take(3))
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: JobCard(
                job: j,
                showTotal: false,
                onTap: () => context.push(AppRoutes.workshopJob(j.id)),
              ),
            ),
        ],
        AsyncError() => const <Widget>[],
        _ => [const Skeleton(height: 110, radius: 16)],
      },
      if (access?.profileId != null) ...[
        const SizedBox(height: AppSpacing.md),
        AppButton.secondary(
          label: WorkshopStrings.publicProfile,
          onPressed: () => context.push(AppRoutes.craftsman(access!.profileId!)),
        ),
      ],
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.workspaceTitle),
      body: RefreshIndicator(
        color: palette.primary,
        backgroundColor: palette.field,
        onRefresh: () => _refresh(ref),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          children: [
            for (final (i, s) in sections.indexed)
              i < 10 ? Entrance(delay: AppMotion.staggered(i), child: s) : s,
          ],
        ),
      ),
    );
  }
}
