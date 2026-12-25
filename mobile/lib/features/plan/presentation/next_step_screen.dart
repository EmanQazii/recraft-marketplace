import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../application/plan_flow.dart';
import '../plan_strings.dart';
import 'widgets/flow_guard.dart';

/// Figma "ReCraft · Choose What to Do Next" (174:1677): buy the materials and make it, or
/// have a craftsman make it. The plan is already saved, which a small note confirms.
class NextStepScreen extends ConsumerWidget {
  const NextStepScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final flow = ref.watch(planFlowProvider);
    if (flow == null) return const FlowGuard(title: PlanStrings.nextTitle);
    final hasListings = flow.saved?.plan.sources.isNotEmpty ?? true;
    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.nextTitle),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          AppSpacing.md,
          AppSpacing.pageGutter,
          AppSpacing.lg,
        ),
        children: [
          const Entrance.pop(child: _SavedNote()),
          const SizedBox(height: AppSpacing.sm),
          Entrance(
            delay: AppMotion.staggered(1),
            child: _OptionCard(
              icon: AppAssets.iconTool,
              title: PlanStrings.makeItTitle,
              body: PlanStrings.makeItBody,
              note: hasListings ? null : PlanStrings.noListings,
              action: AppButton.primary(
                label: PlanStrings.selectMaterials,
                onPressed: hasListings ? () => context.push(AppRoutes.materialSelection) : null,
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          Entrance(
            delay: AppMotion.staggered(2),
            child: _OptionCard(
              icon: AppAssets.iconStore,
              title: PlanStrings.getItMadeTitle,
              body: PlanStrings.getItMadeBody,
              note: PlanStrings.getItMadeNote,
              action: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  AppButton.primary(
                    label: PlanStrings.postPublicJob,
                    icon: Icons.campaign_outlined,
                    onPressed: () {
                      ref.read(planFlowProvider.notifier).setPublicJob(true);
                      context.push(AppRoutes.projectRequest);
                    },
                  ),
                  const SizedBox(height: AppSpacing.xs),
                  AppButton.secondary(
                    label: PlanStrings.chooseCraftsmen,
                    onPressed: () {
                      ref.read(planFlowProvider.notifier).setPublicJob(false);
                      context.push(AppRoutes.craftsmanDiscovery);
                    },
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SavedNote extends StatelessWidget {
  const _SavedNote();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: palette.selection,
          borderRadius: BorderRadius.circular(AppRadii.pill),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.bookmark_added_outlined, size: 15, color: palette.primary),
            const SizedBox(width: 5),
            Flexible(
              child: Text(
                PlanStrings.savedToProjects,
                overflow: TextOverflow.ellipsis,
                style: context.type.micro.copyWith(
                  fontWeight: FontWeight.w500,
                  color: palette.primary,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// One Figma option card: a sand disc with an icon, a title, a line, a note, the action.
class _OptionCard extends StatelessWidget {
  const _OptionCard({
    required this.icon,
    required this.title,
    required this.body,
    required this.action,
    this.note,
  });

  final String icon;
  final String title;
  final String body;
  final String? note;
  final Widget action;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(AppSpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          IdleMotion(
            child: CircleAvatar(
              radius: 21,
              backgroundColor: palette.sand,
              child: AppIcon(icon, size: 20, color: palette.textStrong),
            ),
          ),
          const SizedBox(height: 10),
          Text(title, style: type.headline.copyWith(fontSize: 25, color: palette.textStrong)),
          const SizedBox(height: 6),
          Text(body, style: type.body.copyWith(fontSize: 15, color: palette.textSubtle)),
          if (note != null) ...[
            const SizedBox(height: 6),
            Text(note!, style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle)),
          ],
          const SizedBox(height: AppSpacing.sm),
          action,
        ],
      ),
    );
  }
}
