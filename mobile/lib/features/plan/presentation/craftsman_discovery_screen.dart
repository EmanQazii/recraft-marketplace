import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/domain/craftsman.dart';
import '../../explore/presentation/widgets/async_parts.dart';
import '../../explore/presentation/widgets/explore_navigation.dart';
import '../application/plan_flow.dart';
import '../application/plan_providers.dart';
import '../plan_strings.dart';
import 'widgets/craftsman_pick_card.dart';
import 'widgets/flow_guard.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Craftsman Discovery" (174:1711), from `GET /craftsmen?template=`:
/// craftsmen ranked for this project's skill, then distance and rating, each with their rate
/// for it when they set one. Up to three can be chosen for the quote request.
class CraftsmanDiscoveryScreen extends ConsumerStatefulWidget {
  const CraftsmanDiscoveryScreen({super.key, this.returning = false});

  /// Opened by "Add more" on the request form: continuing goes back to it.
  final bool returning;

  @override
  ConsumerState<CraftsmanDiscoveryScreen> createState() => _CraftsmanDiscoveryScreenState();
}

class _CraftsmanDiscoveryScreenState extends ConsumerState<CraftsmanDiscoveryScreen> {
  final _text = TextEditingController();
  Timer? _debounce;
  String _query = '';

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

  void _toggle(Craftsman c) {
    final ok = ref.read(planFlowProvider.notifier).toggleCraftsman(c);
    if (ok) {
      HapticFeedback.selectionClick();
      return;
    }
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(const SnackBar(content: Text(PlanStrings.maxReached)));
  }

  /// Back to the request when it opened this screen, otherwise onwards to it.
  void _continue() => widget.returning ? context.pop() : context.push(AppRoutes.projectRequest);

  @override
  Widget build(BuildContext context) {
    final flow = ref.watch(planFlowProvider);
    if (flow == null) return const FlowGuard(title: PlanStrings.craftsmenTitle);
    final search = (slug: flow.project.slug, query: _query);
    final chosen = flow.craftsmen;
    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.craftsmenTitle),
      body: CustomScrollView(
        slivers: [
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.md,
              AppSpacing.pageGutter,
              0,
            ),
            sliver: SliverList.list(
              children: [
                ProjectSummaryCard(
                  title: flow.project.title,
                  params: flow.spec.params,
                  quantity: flow.spec.quantity,
                  coverUrl: flow.project.card.coverUrl,
                ),
                const SizedBox(height: AppSpacing.md),
                SearchField(
                  hint: PlanStrings.searchCraftsmen,
                  controller: _text,
                  onChanged: _onChanged,
                  onSubmitted: (v) => setState(() => _query = v.trim()),
                ),
                const PlanHeading(PlanStrings.relevantCraftsmen),
              ],
            ),
          ),
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              0,
              AppSpacing.pageGutter,
              AppSpacing.lg,
            ),
            sliver: switch (ref.watch(craftsmenForProvider(search))) {
              AsyncData(:final value) when value.isEmpty => const SliverToBoxAdapter(
                child: EmptyState(
                  icon: Icons.person_search_outlined,
                  title: PlanStrings.noCraftsmenTitle,
                  message: PlanStrings.noCraftsmenBody,
                ),
              ),
              AsyncData(:final value) => SliverList.separated(
                itemCount: value.length,
                separatorBuilder: (_, _) => const SizedBox(height: 10),
                itemBuilder: (context, i) {
                  final c = value[i];
                  final card = CraftsmanPickCard(
                    identity: CraftsmanIdentity(
                      name: c.name,
                      skill: c.mainSkill,
                      rating: c.ratingAvg,
                      place: [
                        ?c.city,
                        if (c.distanceKm != null) Formats.distance(c.distanceKm!),
                      ].join(', '),
                      photoUrl: c.cover?.thumbUrl,
                    ),
                    labourFee: c.labourFee,
                    available: c.isAvailable,
                    selected: chosen.any((x) => x.id == c.id),
                    onSelect: () => _toggle(c),
                    onProfile: () => context.openCraftsman(c.id),
                  );
                  return i < 8 ? Entrance(delay: AppMotion.staggered(i), child: card) : card;
                },
              ),
              AsyncError(:final error) => SliverToBoxAdapter(
                child: InlineError(
                  error: error,
                  onRetry: () => ref.invalidate(craftsmenForProvider(search)),
                ),
              ),
              _ => SliverList.separated(
                itemCount: 3,
                separatorBuilder: (_, _) => const SizedBox(height: 10),
                itemBuilder: (_, _) => const Skeleton(height: 120, radius: 16),
              ),
            },
          ),
        ],
      ),
      bottomNavigationBar: BottomActionArea(
        above: Padding(
          padding: const EdgeInsets.only(bottom: AppSpacing.xs),
          child: Text(
            PlanStrings.chosen(chosen.length),
            style: context.type.label.copyWith(color: context.palette.primary),
          ),
        ),
        child: AppButton.primary(
          label: PlanStrings.continueToRequest,
          onPressed: chosen.isEmpty ? null : _continue,
        ),
      ),
    );
  }
}
