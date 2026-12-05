import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../explore/application/explore_providers.dart';
import '../../../explore/presentation/widgets/explore_navigation.dart';
import '../../domain/plan_result.dart';
import '../../domain/project.dart';
import '../../plan_strings.dart';
import 'project_cards.dart';

/// Figma "Overall matching status": the verdict and what a match means, with the planner's
/// own reasons underneath.
class MatchStatusCard extends StatelessWidget {
  const MatchStatusCard({super.key, required this.plan});

  final PlanResult plan;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final notes = plan.problems.isNotEmpty ? plan.problems : const <String>[];
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(13),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Entrance.pop(child: VerdictBadge(verdict: plan.verdict)),
          const SizedBox(height: 7),
          Text(
            PlanStrings.matchingNote,
            style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
          ),
          for (final note in notes) ...[
            const SizedBox(height: 4),
            Text(note, style: type.micro.copyWith(fontSize: 13, color: palette.danger)),
          ],
        ],
      ),
    );
  }
}

/// Figma "Required materials": each part with how many pieces the plan needs.
class RequiredParts extends StatelessWidget {
  const RequiredParts({super.key, required this.project, required this.plan});

  final ProjectDetail project;
  final PlanResult plan;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final pieces = <String, int>{};
    for (final p in [
      for (final s in plan.sources) ...s.parts,
      for (final m in plan.missing) ...m.parts,
    ]) {
      pieces[p.key] = (pieces[p.key] ?? 0) + p.pieces;
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final part in project.parts)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Text(
              '${part.name} · ${Formats.count(pieces[part.key] ?? part.quantity * plan.quantity, 'piece')}, '
              '${part.thicknessMm} mm ${part.materialName.toLowerCase()}',
              style: type.bodySmall.copyWith(color: palette.textStrong),
            ),
          ),
      ],
    );
  }
}

/// Figma "Matched primary listing": a listing the plan uses, with its photo and seller city
/// from the listing itself. [footer] adds e.g. "Select" on Material Selection.
class SourceListingCard extends ConsumerWidget {
  const SourceListingCard({super.key, required this.source, this.footer, this.selected = false});

  final PlanSource source;
  final Widget? footer;
  final bool selected;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final listing = ref.watch(listingProvider(source.listingId)).value;
    final city = listing?.seller.city;
    final dims = Formats.dimensions(source.lengthMm, source.widthMm, source.thicknessMm);
    final covers = source.parts.map((p) => p.name).toList();
    return AnimatedContainer(
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: selected ? palette.primary : Colors.transparent, width: 1.5),
      ),
      child: GestureDetector(
        onTap: () => context.openListing(source.listingId),
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.all(13),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  SizedBox(
                    width: 69,
                    height: 59,
                    child: NetImage(url: listing?.cover?.thumbUrl, radius: 10),
                  ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          source.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.label.copyWith(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                            color: palette.textStrong,
                          ),
                        ),
                        Text(
                          [source.sellerName, ?city].join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${Formats.money(source.unitPrice)} / unit',
                          style: type.label.copyWith(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: palette.primary,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 7),
              Text(
                [?dims, PlanStrings.lots(source.units, source.unitsAvailable)].join('  ·  '),
                style: type.micro.copyWith(fontSize: 13, color: palette.textStrong),
              ),
              if (covers.isNotEmpty)
                Text(
                  '${PlanStrings.forParts(covers)} · ${PlanStrings.condition(source.grade.label)}',
                  style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle),
                ),
              ?footer,
            ],
          ),
        ),
      ),
    );
  }
}

/// Figma "Missing support": parts no listing covers, with the new stock that would do.
class MissingCard extends StatelessWidget {
  const MissingCard({super.key, required this.missing});

  final MissingMaterial missing;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final parts = missing.parts.map((p) => p.name).join(', ');
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(13),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            parts.isEmpty ? missing.name : parts,
            style: type.label.copyWith(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: palette.textStrong,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            PlanStrings.noListings,
            style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              Expanded(
                child: Text(
                  '${PlanStrings.buyNew}: ${PlanStrings.units(missing.units, missing.name)}',
                  style: type.micro.copyWith(fontSize: 13, color: palette.textStrong),
                ),
              ),
              Text(
                '~${Formats.money(missing.cost)}',
                style: type.label.copyWith(color: palette.textSubtle),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Figma "Matched cost": an amount with a line saying what it covers.
class CostCard extends StatelessWidget {
  const CostCard({super.key, required this.title, required this.amount, required this.note});

  final String title;
  final int amount;
  final String note;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(13),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(title, style: type.label.copyWith(color: palette.textStrong)),
              ),
              TweenAnimationBuilder<int>(
                tween: IntTween(begin: 0, end: amount),
                duration: AppMotion.slow,
                curve: AppMotion.decelerate,
                builder: (context, value, _) => Text(
                  Formats.money(value),
                  style: type.label.copyWith(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: palette.primary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(note, style: type.micro.copyWith(fontSize: 12, color: palette.textSubtle)),
        ],
      ),
    );
  }
}
