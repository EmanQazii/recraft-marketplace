import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/presentation/widgets/async_parts.dart';
import '../application/plan_flow.dart';
import '../application/plan_providers.dart';
import '../domain/plan_result.dart';
import '../plan_strings.dart';
import 'widgets/flow_guard.dart';
import 'widgets/plan_location.dart';
import 'widgets/plan_parts.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Material Matching Results" (174:1658), from `POST /plans/preview` at the
/// chosen sizes: the verdict, the parts, the listings that fit, what must be bought new, and
/// the costs. Continuing saves the plan (`POST /plans`), which quote requests need.
class MaterialMatchingScreen extends ConsumerStatefulWidget {
  const MaterialMatchingScreen({super.key});

  @override
  ConsumerState<MaterialMatchingScreen> createState() => _MaterialMatchingScreenState();
}

class _MaterialMatchingScreenState extends ConsumerState<MaterialMatchingScreen> {
  bool _saving = false;

  Future<void> _continue() async {
    setState(() => _saving = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      await ref.read(planFlowProvider.notifier).ensureSaved();
      ref.invalidate(myPlansProvider);
      if (mounted) await context.push(AppRoutes.nextStep);
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final flow = ref.watch(planFlowProvider);
    if (flow == null) return const FlowGuard(title: PlanStrings.matchingTitle);
    final preview = ref.watch(planPreviewProvider(flow.spec));
    final plan = preview.value;
    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.matchingTitle),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          AppSpacing.md,
          AppSpacing.pageGutter,
          AppSpacing.lg,
        ),
        children: [
          ProjectSummaryCard(
            title: flow.project.title,
            params: flow.spec.params,
            quantity: flow.spec.quantity,
            coverUrl: flow.project.card.coverUrl,
          ),
          const SizedBox(height: 10),
          PlanLocation(
            body: PlanStrings.addLocationBody,
            onSaved: ref.read(planFlowProvider.notifier).locationChanged,
          ),
          const SizedBox(height: AppSpacing.md),
          switch (preview) {
            AsyncData(:final value) => _Results(plan: value),
            AsyncError(:final error) => InlineError(
              error: error,
              onRetry: () => ref.invalidate(planPreviewProvider(flow.spec)),
            ),
            _ => const _Checking(),
          },
        ],
      ),
      bottomNavigationBar: BottomActionArea(
        child: AppButton.primary(
          label: PlanStrings.continueToOptions,
          loading: _saving,
          onPressed: plan == null || plan.problems.isNotEmpty ? null : _continue,
        ),
      ),
    );
  }
}

class _Checking extends StatelessWidget {
  const _Checking();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            SizedBox.square(
              dimension: 16,
              child: CircularProgressIndicator(strokeWidth: 2, color: palette.primary),
            ),
            const SizedBox(width: AppSpacing.xs),
            Text(
              PlanStrings.checking,
              style: context.type.bodySmall.copyWith(color: palette.textSubtle),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.md),
        const Skeleton(height: 70, radius: 16),
        const SizedBox(height: AppSpacing.md),
        const Skeleton(width: 200, height: 22),
        const SizedBox(height: AppSpacing.xs),
        const Skeleton(height: 120, radius: 16),
      ],
    );
  }
}

class _Results extends ConsumerWidget {
  const _Results({required this.plan});

  final PlanResult plan;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final project = ref.watch(planFlowProvider)!.project;
    final sections = <Widget>[
      MatchStatusCard(plan: plan),
      const PlanHeading(PlanStrings.requiredMaterials),
      RequiredParts(project: project, plan: plan),
      if (plan.sources.isNotEmpty) ...[
        const PlanHeading(PlanStrings.matchingListings, top: 12),
        for (final s in plan.sources)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: SourceListingCard(source: s),
          ),
      ],
      if (plan.missing.isNotEmpty) ...[
        const PlanHeading(PlanStrings.missingTitle, top: 12),
        for (final m in plan.missing)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: MissingCard(missing: m),
          ),
      ],
      if (plan.extras.isNotEmpty) ...[
        const PlanHeading(PlanStrings.alsoNeeded, top: 12),
        for (final e in plan.extras)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text(
              [e.name, if (e.cost != null) '~${Formats.money(e.cost!)}'].join('  ·  '),
              style: type.bodySmall.copyWith(color: palette.textStrong),
            ),
          ),
        const SizedBox(height: 10),
      ],
      if (plan.sources.isNotEmpty) ...[
        CostCard(
          title: PlanStrings.estimatedCost,
          amount: plan.costs.material,
          note: PlanStrings.estimatedCostNote,
        ),
        const SizedBox(height: 10),
      ],
      CostCard(
        title: PlanStrings.totalEstimate,
        amount: plan.costs.total,
        note: plan.hasDestination ? PlanStrings.totalEstimateNote : PlanStrings.noDestinationNote,
      ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final (i, s) in sections.indexed)
          i < 8 ? Entrance(delay: AppMotion.staggered(i), child: s) : s,
      ],
    );
  }
}
