import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../../saved/presentation/save_button.dart';
import '../application/plan_flow.dart';
import '../application/plan_providers.dart';
import '../domain/project.dart';
import '../plan_strings.dart';
import 'widgets/customize_sheet.dart';
import 'widgets/project_cards.dart';

/// Figma "ReCraft · Project Details" (174:1651), from `GET /projects/{slug}`: the cover,
/// difficulty and time, the sizes with "Customize" (real sliders within the project's
/// limits), the parts, the steps, and what else is needed. "Check Material Availability"
/// plans it against live listings.
class ProjectDetailScreen extends ConsumerWidget {
  const ProjectDetailScreen({super.key, required this.slug});

  final String slug;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return switch (ref.watch(projectProvider(slug))) {
      AsyncData(:final value) => _Loaded(project: value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(projectProvider(slug)),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _Loaded extends ConsumerWidget {
  const _Loaded({required this.project});

  final ProjectDetail project;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final p = project.card;
    final flow = ref.watch(planFlowProvider);
    final planning = flow?.project.slug == project.slug ? flow : null;
    final params = planning?.spec.params ?? project.defaults;
    final quantity = planning?.spec.quantity ?? 1;

    Future<void> customize() async {
      final choice = await showCustomizeSheet(
        context,
        project: project,
        params: params,
        quantity: quantity,
      );
      if (choice == null) return;
      ref.read(planFlowProvider.notifier)
        ..start(project)
        ..setSizes(choice.params, quantity: choice.quantity);
    }

    void check() {
      ref.read(planFlowProvider.notifier).start(project);
      context.push(AppRoutes.materialMatching);
    }

    return DetailScaffold(
      actions: [SaveButton(type: 'template', id: p.id, size: 44)],
      bottomBar: BottomActionArea(
        child: AppButton.primary(label: PlanStrings.checkAvailability, onPressed: check),
      ),
      children: [
        SizedBox(
          height: 220,
          child: ProjectCover(url: p.coverUrl, radius: 15, illustration: p.coverIsIllustration),
        ),
        const SizedBox(height: AppSpacing.md),
        Text(
          p.title,
          style: type.title.copyWith(fontSize: 30, height: 1.15, color: palette.textStrong),
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [_Pill(projectMeta(p), strong: true), _Pill(p.category.name)],
        ),
        if (project.description != null) ...[
          const SizedBox(height: AppSpacing.sm),
          Text(
            project.description!,
            style: type.body.copyWith(fontSize: 15, height: 1.35, color: palette.textSubtle),
          ),
        ],
        const SizedBox(height: AppSpacing.md),
        _DimensionsCard(
          project: project,
          params: params,
          quantity: quantity,
          onCustomize: project.parameters.isEmpty ? null : customize,
        ),
        const SizedBox(height: AppSpacing.lg),
        DetailSection(
          title: PlanStrings.materialsRequired,
          divider: false,
          child: _Parts(parts: project.parts),
        ),
        if (project.steps.isNotEmpty)
          DetailSection(
            title: PlanStrings.steps,
            child: _Steps(steps: project.steps),
          ),
        if (project.extras.isNotEmpty)
          DetailSection(
            title: PlanStrings.extras,
            child: _Extras(project: project),
          ),
        if (project.safetyNote.isNotEmpty) ...[
          const SizedBox(height: AppSpacing.md),
          _SafetyNote(text: project.safetyNote),
        ],
      ],
    );
  }
}

class _Pill extends StatelessWidget {
  const _Pill(this.label, {this.strong = false});

  final String label;
  final bool strong;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: strong ? palette.sand : palette.highlight,
        borderRadius: BorderRadius.circular(13),
      ),
      child: Text(
        label,
        style: context.type.micro.copyWith(
          fontSize: 12,
          fontWeight: FontWeight.w500,
          color: palette.textStrong,
        ),
      ),
    );
  }
}

/// Figma "Dimensions" card: the sizes and "Customize". The numbers roll when they change.
class _DimensionsCard extends StatelessWidget {
  const _DimensionsCard({
    required this.project,
    required this.params,
    required this.quantity,
    required this.onCustomize,
  });

  final ProjectDetail project;
  final Map<String, int> params;
  final int quantity;
  final VoidCallback? onCustomize;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final sizes = PlanStrings.sizes(params);
    final labels = project.parameters.map((p) => p.label).join(' × ');
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.fromLTRB(14, 10, 6, 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  PlanStrings.dimensions,
                  style: type.headline.copyWith(fontSize: 22, color: palette.textStrong),
                ),
              ),
              if (onCustomize != null)
                TextButton.icon(
                  onPressed: onCustomize,
                  icon: const Icon(Icons.tune_rounded, size: 16),
                  label: const Text(PlanStrings.customize),
                  style: TextButton.styleFrom(
                    foregroundColor: palette.accent,
                    textStyle: type.label.copyWith(fontWeight: FontWeight.w700),
                  ),
                ),
            ],
          ),
          AnimatedSwitcher(
            duration: AppMotion.medium,
            transitionBuilder: (child, animation) => FadeTransition(
              opacity: animation,
              child: SlideTransition(
                position: Tween(begin: const Offset(0, 0.4), end: Offset.zero).animate(animation),
                child: child,
              ),
            ),
            layoutBuilder: (current, previous) =>
                Stack(alignment: Alignment.centerLeft, children: [...previous, ?current]),
            child: Text(
              quantity > 1 ? '$sizes · × $quantity' : sizes,
              key: ValueKey('$sizes$quantity'),
              style: type.label.copyWith(fontSize: 15, color: palette.textSubtle),
            ),
          ),
          if (labels.isNotEmpty)
            Text(labels, style: type.micro.copyWith(color: palette.textSubtle)),
        ],
      ),
    );
  }
}

class _Parts extends StatelessWidget {
  const _Parts({required this.parts});

  final List<ProjectPart> parts;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      children: [
        for (final part in parts)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Padding(
                  padding: const EdgeInsets.only(top: 6, right: 10),
                  child: Icon(Icons.circle, size: 6, color: palette.primary),
                ),
                Expanded(
                  child: Text.rich(
                    TextSpan(
                      text: PlanStrings.part(part.quantity, part.name),
                      style: type.bodySmall.copyWith(color: palette.textStrong),
                      children: [
                        TextSpan(
                          text: '  ${part.thicknessMm} mm ${part.materialName.toLowerCase()}',
                          style: type.micro.copyWith(color: palette.textSubtle),
                        ),
                      ],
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

/// Numbered steps; long lists show the first three until expanded.
class _Steps extends StatefulWidget {
  const _Steps({required this.steps});

  final List<String> steps;

  @override
  State<_Steps> createState() => _StepsState();
}

class _StepsState extends State<_Steps> {
  bool _open = false;

  static const _preview = 3;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final steps = widget.steps;
    final shown = _open ? steps : steps.take(_preview).toList();
    return AnimatedSize(
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      alignment: Alignment.topCenter,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (final (i, step) in shown.indexed)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CircleAvatar(
                    radius: 11,
                    backgroundColor: palette.sand,
                    child: Text(
                      '${i + 1}',
                      style: type.micro.copyWith(
                        fontWeight: FontWeight.w700,
                        color: palette.textStrong,
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      step,
                      style: type.bodySmall.copyWith(height: 1.35, color: palette.textStrong),
                    ),
                  ),
                ],
              ),
            ),
          if (steps.length > _preview)
            TextButton(
              onPressed: () => setState(() => _open = !_open),
              style: TextButton.styleFrom(
                foregroundColor: palette.accent,
                padding: EdgeInsets.zero,
              ),
              child: Text(_open ? 'Show fewer steps' : 'Show all ${steps.length} steps'),
            ),
        ],
      ),
    );
  }
}

class _Extras extends StatelessWidget {
  const _Extras({required this.project});

  final ProjectDetail project;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    String qty(double q) => q == q.roundToDouble() ? q.toInt().toString() : q.toString();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final e in project.extras)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 3),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    '${e.name} × ${qty(e.quantity)}',
                    style: type.bodySmall.copyWith(color: palette.textStrong),
                  ),
                ),
                if (e.unitPrice != null)
                  Text(
                    '~${Formats.money(e.unitPrice!)}',
                    style: type.micro.copyWith(color: palette.textSubtle),
                  ),
              ],
            ),
          ),
        const SizedBox(height: 4),
        Text(
          project.estimateNote ?? PlanStrings.extrasNote,
          style: type.micro.copyWith(color: palette.textSubtle),
        ),
      ],
    );
  }
}

class _SafetyNote extends StatelessWidget {
  const _SafetyNote({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: palette.highlight, borderRadius: BorderRadius.circular(12)),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.health_and_safety_outlined, size: 18, color: palette.textSubtle),
          const SizedBox(width: AppSpacing.xs),
          Expanded(
            child: Text(
              text,
              style: context.type.micro.copyWith(height: 1.35, color: palette.textSubtle),
            ),
          ),
        ],
      ),
    );
  }
}
