import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../explore/presentation/widgets/hero_maybe.dart';
import '../../domain/plan_result.dart';
import '../../domain/project.dart';
import '../../plan_strings.dart';

/// "Intermediate · 3–4 hrs".
String projectMeta(ProjectCard p) =>
    [p.difficulty.label, PlanStrings.hours(p.estHours)].where((s) => s.isNotEmpty).join(' · ');

/// The project cover, with an "Illustration" tag when it is not a photo of a real build.
class ProjectCover extends StatelessWidget {
  const ProjectCover({
    super.key,
    required this.url,
    this.radius = 9,
    this.illustration = false,
    this.heroTag,
  });

  final String? url;
  final double radius;
  final bool illustration;
  final Object? heroTag;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return HeroMaybe(
      tag: heroTag,
      child: Stack(
        fit: StackFit.expand,
        children: [
          NetImage(url: url, radius: radius, placeholderIcon: Icons.handyman_outlined),
          if (illustration)
            Positioned(
              left: 6,
              bottom: 6,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: palette.field.withValues(alpha: 0.9),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  child: Text(
                    PlanStrings.illustration,
                    style: context.type.micro.copyWith(fontSize: 10, color: palette.textSubtle),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// Figma "Idea" card in the Plan Home carousels: photo, title, difficulty and time.
class ProjectIdeaCard extends StatelessWidget {
  const ProjectIdeaCard({super.key, required this.project, required this.onTap});

  final ProjectCard project;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final verdict = project.verdict;
    return Semantics(
      button: true,
      label: project.title,
      child: PressScale(
        child: GestureDetector(
          onTap: onTap,
          child: SurfaceCard(
            radius: 16,
            padding: const EdgeInsets.all(8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(
                  height: 104,
                  width: double.infinity,
                  child: ProjectCover(
                    url: project.coverUrl,
                    illustration: project.coverIsIllustration,
                  ),
                ),
                const SizedBox(height: 7),
                Text(
                  project.title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.label.copyWith(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: palette.textStrong,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  projectMeta(project),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                ),
                if (verdict != null && verdict != Verdict.notFeasible) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Icon(
                        verdict == Verdict.feasible
                            ? Icons.check_circle_outline_rounded
                            : Icons.error_outline_rounded,
                        size: 13,
                        color: palette.primary,
                      ),
                      const SizedBox(width: 3),
                      Flexible(
                        child: Text(
                          verdict.label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(fontSize: 11, color: palette.primary),
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The badge for a saved plan's stage in "My Projects".
class StageBadge extends StatelessWidget {
  const StageBadge({super.key, required this.stage});

  final ProjectStage stage;

  @override
  Widget build(BuildContext context) {
    final (tone, icon) = switch (stage) {
      ProjectStage.saved => (StatusTone.neutral, Icons.check_circle_outline_rounded),
      ProjectStage.requested => (StatusTone.waiting, Icons.schedule_rounded),
      ProjectStage.inProgress => (StatusTone.positive, Icons.handyman_outlined),
      ProjectStage.closed => (StatusTone.neutral, Icons.block_outlined),
    };
    return StatusBadge(label: stage.label, tone: tone, icon: icon);
  }
}

/// How much of a plan the marketplace covers.
class VerdictBadge extends StatelessWidget {
  const VerdictBadge({super.key, required this.verdict});

  final Verdict verdict;

  @override
  Widget build(BuildContext context) {
    final (tone, icon) = switch (verdict) {
      Verdict.feasible => (StatusTone.positive, Icons.check_circle_outline_rounded),
      Verdict.possibleWithExtras => (StatusTone.waiting, Icons.error_outline_rounded),
      Verdict.notFeasible => (StatusTone.attention, Icons.cancel_outlined),
    };
    return StatusBadge(label: verdict.label, tone: tone, icon: icon);
  }
}

/// Figma "My project" card: photo, title, stage, what the match found, and Continue.
class MyProjectCard extends StatelessWidget {
  const MyProjectCard({super.key, required this.plan, required this.onContinue});

  final SavedPlanCard plan;
  final VoidCallback onContinue;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final stage = plan.stage;
    return PressScale(
      child: GestureDetector(
        onTap: onContinue,
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.fromLTRB(13, 13, 13, 4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  SizedBox(
                    width: 86,
                    height: 69,
                    child: ProjectCover(url: plan.coverUrl, radius: 12),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          plan.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.label.copyWith(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                            color: palette.textStrong,
                          ),
                        ),
                        const SizedBox(height: 5),
                        StageBadge(stage: stage),
                        const SizedBox(height: 5),
                        Text(
                          '${PlanStrings.sizes(plan.params)} · '
                          '${PlanStrings.matchLine(plan.matchedCount, plan.missingCount)}',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              TextButton(
                onPressed: onContinue,
                style: TextButton.styleFrom(
                  foregroundColor: palette.accent,
                  padding: const EdgeInsets.symmetric(horizontal: 4),
                  textStyle: type.label.copyWith(fontSize: 14, fontWeight: FontWeight.w700),
                ),
                child: Text(
                  stage == ProjectStage.saved ? PlanStrings.continueLabel : PlanStrings.viewQuotes,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// The project at the top of each flow screen: photo, title and the chosen sizes.
class ProjectSummaryCard extends StatelessWidget {
  const ProjectSummaryCard({
    super.key,
    required this.title,
    required this.params,
    this.coverUrl,
    this.quantity = 1,
  });

  final String title;
  final Map<String, int> params;
  final String? coverUrl;
  final int quantity;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final sizes = PlanStrings.sizes(params);
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(10),
      child: Row(
        children: [
          SizedBox(width: 76, height: 60, child: ProjectCover(url: coverUrl, radius: 10)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: type.label.copyWith(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: palette.textStrong,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  quantity > 1 ? '$sizes · × $quantity' : sizes,
                  style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// A section heading (the headline style, 22).
class PlanHeading extends StatelessWidget {
  const PlanHeading(this.title, {super.key, this.trailing, this.top = 20, this.leading});

  final String title;
  final Widget? trailing;
  final double top;

  /// A small drawing before the title.
  final Widget? leading;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(top: top, bottom: 8),
      child: Row(
        children: [
          if (leading != null) ...[leading!, const SizedBox(width: 8)],
          Expanded(
            child: Semantics(
              header: true,
              child: Text(
                title,
                style: context.type.headline.copyWith(color: context.palette.textStrong),
              ),
            ),
          ),
          ?trailing,
        ],
      ),
    );
  }
}
