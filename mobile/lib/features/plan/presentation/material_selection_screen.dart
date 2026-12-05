import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/application/explore_providers.dart';
import '../../purchasing/application/cart_controller.dart';
import '../../purchasing/domain/cart_item.dart';
import '../../purchasing/presentation/add_to_items.dart';
import '../application/plan_flow.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';
import '../plan_strings.dart';
import 'widgets/flow_guard.dart';
import 'widgets/plan_parts.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Material Selection" (174:1692): for each part, the listings the saved
/// plan found (Select to include them) or "Missing". Reviewing adds the chosen listings to
/// Selected Items at the quantity the plan needs, ready for a purchase request.
class MaterialSelectionScreen extends ConsumerStatefulWidget {
  const MaterialSelectionScreen({super.key});

  @override
  ConsumerState<MaterialSelectionScreen> createState() => _MaterialSelectionScreenState();
}

class _MaterialSelectionScreenState extends ConsumerState<MaterialSelectionScreen> {
  final _chosen = <int>{};
  bool _adding = false;

  void _toggle(PlanSource s) {
    HapticFeedback.selectionClick();
    setState(
      () => _chosen.contains(s.listingId) ? _chosen.remove(s.listingId) : _chosen.add(s.listingId),
    );
  }

  /// Adds each chosen listing at the plan's quantity (or keeps a larger one already chosen).
  Future<void> _review(List<PlanSource> sources) async {
    setState(() => _adding = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      final listings = await Future.wait([
        for (final s in sources) ref.read(listingProvider(s.listingId).future),
      ]);
      final cart = ref.read(cartProvider.notifier);
      for (final (i, listing) in listings.indexed) {
        final item = CartItem.fromListing(listing, quantity: sources[i].units);
        final existing = ref.read(cartProvider).where((c) => c.key == item.key).firstOrNull;
        if (existing == null) {
          cart.add(item);
        } else if (existing.quantity < item.quantity) {
          cart.setQuantity(existing, item.quantity);
        }
      }
      if (mounted) openSelectedItems(context);
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _adding = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final flow = ref.watch(planFlowProvider);
    final plan = flow?.saved?.plan;
    if (flow == null || plan == null) return const FlowGuard(title: PlanStrings.selectionTitle);

    final chosen = plan.sources.where((s) => _chosen.contains(s.listingId)).toList();
    final units = chosen.fold<int>(0, (n, s) => n + s.units);
    final total = chosen.fold<int>(0, (n, s) => n + s.cost);
    final groups = _groups(flow.project, plan);

    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.selectionTitle),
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
          for (final (i, group) in groups.indexed)
            Entrance(
              delay: AppMotion.staggered(i + 1),
              child: _PartGroup(group: group, chosen: _chosen, onToggle: _toggle),
            ),
          if (plan.missing.isNotEmpty) ...[
            const PlanHeading(PlanStrings.missingMaterials),
            for (final m in plan.missing)
              Text(
                m.parts.map((p) => p.name).join(', '),
                style: context.type.label.copyWith(color: context.palette.accent),
              ),
            const SizedBox(height: 4),
            Text(
              PlanStrings.continueAnyway,
              style: context.type.micro.copyWith(fontSize: 13, color: context.palette.textSubtle),
            ),
          ],
        ],
      ),
      bottomNavigationBar: BottomActionArea(
        leading: PlanStrings.lotsSelected(units),
        trailing: Formats.money(total),
        child: AppButton.primary(
          label: PlanStrings.reviewSelected,
          loading: _adding,
          onPressed: chosen.isEmpty ? null : () => _review(chosen),
        ),
      ),
    );
  }

  /// One group per part, in the project's order. A listing that covers several parts is
  /// shown under the first.
  List<_Group> _groups(ProjectDetail project, PlanResult plan) {
    final placed = <int>{};
    return [
      for (final part in project.parts)
        _Group(
          name: part.name,
          sources: [
            for (final s in plan.sources)
              if (s.parts.any((p) => p.key == part.key) && placed.add(s.listingId)) s,
          ],
          missing: plan.missing.any((m) => m.parts.any((p) => p.key == part.key)),
        ),
    ].where((g) => g.sources.isNotEmpty || g.missing).toList();
  }
}

class _Group {
  const _Group({required this.name, required this.sources, required this.missing});

  final String name;
  final List<PlanSource> sources;
  final bool missing;
}

class _PartGroup extends StatelessWidget {
  const _PartGroup({required this.group, required this.chosen, required this.onToggle});

  final _Group group;
  final Set<int> chosen;
  final ValueChanged<PlanSource> onToggle;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final found = group.sources.isNotEmpty;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        PlanHeading(
          group.name,
          trailing: found
              ? const StatusBadge(
                  label: PlanStrings.available,
                  tone: StatusTone.positive,
                  icon: Icons.check_circle_outline_rounded,
                )
              : const StatusBadge(
                  label: PlanStrings.missing,
                  tone: StatusTone.attention,
                  icon: Icons.cancel_outlined,
                ),
        ),
        if (!found)
          Text(
            PlanStrings.missingBody,
            style: type.micro.copyWith(fontSize: 13, color: palette.accent),
          ),
        for (final s in group.sources)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: SourceListingCard(
              source: s,
              selected: chosen.contains(s.listingId),
              footer: Align(
                alignment: Alignment.centerLeft,
                child: _SelectButton(
                  selected: chosen.contains(s.listingId),
                  onPressed: () => onToggle(s),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// "Select", turning into a filled "Selected" with a tick.
class _SelectButton extends StatelessWidget {
  const _SelectButton({required this.selected, required this.onPressed});

  final bool selected;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Padding(
      padding: const EdgeInsets.only(top: 6),
      child: AnimatedSwitcher(
        duration: AppMotion.fast,
        transitionBuilder: (child, animation) => ScaleTransition(scale: animation, child: child),
        child: selected
            ? FilledButton.icon(
                key: const ValueKey('selected'),
                onPressed: onPressed,
                icon: const Icon(Icons.check_rounded, size: 16),
                label: const Text(PlanStrings.selected),
                style: FilledButton.styleFrom(
                  backgroundColor: palette.primary,
                  minimumSize: const Size(0, 36),
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                ),
              )
            : TextButton(
                key: const ValueKey('select'),
                onPressed: onPressed,
                style: TextButton.styleFrom(
                  foregroundColor: palette.accent,
                  minimumSize: const Size(0, 36),
                  textStyle: context.type.label.copyWith(fontWeight: FontWeight.w700),
                ),
                child: const Text(PlanStrings.select),
              ),
      ),
    );
  }
}
