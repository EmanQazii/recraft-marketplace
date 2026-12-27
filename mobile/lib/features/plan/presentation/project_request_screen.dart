import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../explore/domain/craftsman.dart';
import '../../purchasing/application/delivery_location.dart';
import '../application/plan_flow.dart';
import '../application/plan_providers.dart';
import '../data/plan_repository.dart';
import '../domain/plan_result.dart';
import '../domain/quote_request.dart';
import '../plan_strings.dart';
import 'widgets/customize_sheet.dart';
import 'widgets/flow_guard.dart';
import 'widgets/plan_location.dart';
import 'widgets/plan_navigation.dart';
import 'widgets/project_cards.dart';
import 'widgets/reference_photos.dart';

/// Figma "ReCraft · Project Request Form" (174:1730), sent as `POST /requests` (a template
/// request for the saved plan) to the chosen craftsmen. Added to the Figma form: who provides
/// the materials (backend C5), an optional budget and delivery address. Photos are uploaded
/// once the request exists.
class ProjectRequestScreen extends ConsumerStatefulWidget {
  const ProjectRequestScreen({super.key});

  @override
  ConsumerState<ProjectRequestScreen> createState() => _ProjectRequestScreenState();
}

class _ProjectRequestScreenState extends ConsumerState<ProjectRequestScreen> with FormSubmitter {
  final _notes = TextEditingController();
  final _budget = TextEditingController();
  final _address = TextEditingController();
  final _scroll = ScrollController();
  final _locationKey = GlobalKey();
  MaterialMode _mode = MaterialMode.craftsmanSources;
  List<String> _photos = const [];

  @override
  void dispose() {
    _notes.dispose();
    _budget.dispose();
    _address.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _edit(PlanFlowState flow) async {
    final choice = await showCustomizeSheet(
      context,
      project: flow.project,
      params: flow.spec.params,
      quantity: flow.spec.quantity,
    );
    if (choice != null) {
      ref.read(planFlowProvider.notifier).setSizes(choice.params, quantity: choice.quantity);
    }
  }

  /// A public job is offered around the buyer's location, so ask for it here rather than let
  /// the server refuse the job.
  Future<void> _submit() async {
    final publicJob = ref.read(planFlowProvider)?.publicJob ?? false;
    if (!publicJob || await ref.read(deliveryLocationProvider.future) != null) return _send();
    if (!mounted) return;
    setState(() {
      formError = PlanStrings.jobLocationRequired;
      failedAttempts++;
    });
    // The list builds lazily: go up first, so the card exists, then bring it into view.
    await _scroll.animateTo(0, duration: AppMotion.medium, curve: AppMotion.emphasized);
    final card = _locationKey.currentContext;
    if (card == null || !card.mounted) return;
    await Scrollable.ensureVisible(
      card,
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      alignment: 0.5, // clear of the error banner, which opens over the bottom of the page
    );
  }

  Future<void> _send() => submitForm(() async {
    final flow = ref.read(planFlowProvider)!;
    final repository = ref.read(planRepositoryProvider);
    final router = GoRouter.of(context);
    final messenger = ScaffoldMessenger.of(context);
    String? text(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();

    final saved = await ref.read(planFlowProvider.notifier).ensureSaved();
    final request = await repository.sendRequest(
      planId: saved.id,
      craftsmanIds: [for (final c in flow.craftsmen) c.id],
      publicJob: flow.publicJob,
      materialMode: _mode,
      description: text(_notes),
      budget: int.tryParse(_budget.text.trim()),
      deliveryAddress: text(_address),
    );
    var photosFailed = false;
    for (final path in _photos) {
      try {
        await repository.addPhoto(request.id, path);
      } on Object {
        photosFailed = true;
      }
    }
    unawaited(HapticFeedback.mediumImpact());
    messenger.showSnackBar(
      SnackBar(
        content: Text(
          photosFailed
              ? PlanStrings.photosFailed
              : flow.publicJob
              ? PlanStrings.jobPosted
              : PlanStrings.requestSent,
        ),
      ),
    );
    router.go(AppRoutes.plan);
    unawaited(router.push(AppRoutes.quoteRequest(request.id)));
    ref
      ..invalidate(myPlansProvider)
      ..read(planFlowProvider.notifier).finish();
  });

  @override
  Widget build(BuildContext context) {
    final flow = ref.watch(planFlowProvider);
    if (flow == null) return const FlowGuard(title: PlanStrings.requestTitle);
    final palette = context.palette;
    final type = context.type;
    final plan = flow.saved?.plan ?? ref.watch(planPreviewProvider(flow.spec)).value;

    final sections = <Widget>[
      _ProjectHeader(flow: flow),
      const SizedBox(height: AppSpacing.md),
      SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.fromLTRB(13, 6, 6, 13),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    PlanStrings.customizedDimensions,
                    style: type.headline.copyWith(color: palette.textStrong),
                  ),
                ),
                TextButton(
                  onPressed: flow.project.parameters.isEmpty ? null : () => _edit(flow),
                  style: TextButton.styleFrom(foregroundColor: palette.accent),
                  child: const Text(PlanStrings.edit),
                ),
              ],
            ),
            Text(
              flow.spec.quantity > 1
                  ? '${PlanStrings.sizes(flow.spec.params)} · × ${flow.spec.quantity}'
                  : PlanStrings.sizes(flow.spec.params),
              style: type.label.copyWith(color: palette.primary),
            ),
          ],
        ),
      ),
      if (flow.publicJob) ...[
        const PlanHeading(PlanStrings.whoCanQuote),
        _PublicJobNote(
          onChoose: () {
            ref.read(planFlowProvider.notifier).setPublicJob(false);
            context.addMoreCraftsmen();
          },
        ),
      ] else ...[
        PlanHeading(
          PlanStrings.selectedCraftsmen,
          trailing: flow.craftsmen.length < maxCraftsmen
              ? TextButton(
                  onPressed: context.addMoreCraftsmen,
                  style: TextButton.styleFrom(foregroundColor: palette.accent),
                  child: const Text(PlanStrings.addMore),
                )
              : null,
        ),
        _ChosenCraftsmen(craftsmen: flow.craftsmen),
      ],
      const SizedBox(height: 10),
      PlanLocation(
        key: _locationKey,
        body: flow.publicJob ? PlanStrings.addJobLocationBody : PlanStrings.addRequestLocationBody,
        onSaved: () => setState(() => formError = null),
      ),
      const PlanHeading(PlanStrings.materialAvailability),
      _Availability(plan: plan),
      const PlanHeading(PlanStrings.materials),
      Wrap(
        spacing: 6,
        runSpacing: 6,
        children: [
          for (final mode in MaterialMode.values)
            ChoicePill(
              label: mode.label,
              selected: _mode == mode,
              onTap: () => setState(() => _mode = mode),
            ),
        ],
      ),
      const SizedBox(height: AppSpacing.lg),
      AppTextField(
        label: PlanStrings.notes,
        hint: PlanStrings.notesHint,
        controller: _notes,
        maxLines: null,
        minLines: 2,
        textCapitalization: TextCapitalization.sentences,
      ),
      const SizedBox(height: AppSpacing.md),
      AppTextField(
        label: PlanStrings.budget,
        hint: PlanStrings.budgetHint,
        controller: _budget,
        keyboardType: TextInputType.number,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly],
        errorText: fieldError('budget'),
      ),
      const SizedBox(height: AppSpacing.md),
      AppTextField(
        label: PlanStrings.deliveryAddress,
        hint: PlanStrings.deliveryAddressHint,
        controller: _address,
        textCapitalization: TextCapitalization.sentences,
        errorText: fieldError('delivery_address'),
      ),
      const PlanHeading(PlanStrings.referenceImages),
      ReferencePhotos(paths: _photos, onChanged: (p) => setState(() => _photos = p)),
      const SizedBox(height: AppSpacing.md),
      Text(
        flow.publicJob ? PlanStrings.publicFootnote : PlanStrings.requestFootnote,
        style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
      ),
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.requestTitle),
      body: Form(
        key: formKey,
        autovalidateMode: autovalidate,
        child: ListView(
          controller: _scroll,
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.pageGutter,
            AppSpacing.md,
            AppSpacing.pageGutter,
            0,
          ),
          children: [
            for (final (i, s) in sections.indexed)
              i < 10 ? Entrance(delay: AppMotion.staggered(i ~/ 2), child: s) : s,
          ],
        ),
      ),
      bottomNavigationBar: BottomActionArea(
        above: FormBanner(message: formError),
        child: Shake(
          trigger: failedAttempts,
          child: AppButton.primary(
            label: flow.publicJob ? PlanStrings.postJob : PlanStrings.sendRequest,
            loading: submitting,
            onPressed: flow.canSend ? _submit : null,
          ),
        ),
      ),
    );
  }
}

/// A public job: who sees it and for how long, with a way back to choosing craftsmen.
class _PublicJobNote extends StatelessWidget {
  const _PublicJobNote({required this.onChoose});

  final VoidCallback onChoose;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.fromLTRB(13, 13, 6, 6),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 16,
                backgroundColor: palette.timberTint,
                child: Icon(Icons.campaign_outlined, size: 18, color: palette.primary),
              ),
              const SizedBox(width: 10),
              Text(
                PlanStrings.publicJobTitle,
                style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.textStrong),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Padding(
            padding: const EdgeInsets.only(right: 7),
            child: Text(
              PlanStrings.publicJobBody,
              style: type.bodySmall.copyWith(color: palette.textSubtle),
            ),
          ),
          Align(
            alignment: Alignment.centerRight,
            child: TextButton(
              onPressed: onChoose,
              style: TextButton.styleFrom(foregroundColor: palette.accent),
              child: const Text(PlanStrings.chooseInstead),
            ),
          ),
        ],
      ),
    );
  }
}

/// Figma "Project summary": the large cover and the title.
class _ProjectHeader extends StatelessWidget {
  const _ProjectHeader({required this.flow});

  final PlanFlowState flow;

  @override
  Widget build(BuildContext context) {
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            height: 136,
            width: double.infinity,
            child: ProjectCover(url: flow.project.card.coverUrl, radius: 12),
          ),
          const SizedBox(height: 8),
          Text(
            flow.project.title,
            style: context.type.tabTitle.copyWith(color: context.palette.textStrong),
          ),
        ],
      ),
    );
  }
}

/// The chosen craftsmen as removable rows, or the hint to choose one.
class _ChosenCraftsmen extends ConsumerWidget {
  const _ChosenCraftsmen({required this.craftsmen});

  final List<Craftsman> craftsmen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    return AnimatedSize(
      duration: AppMotion.medium,
      curve: AppMotion.emphasized,
      alignment: Alignment.topCenter,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            PlanStrings.chosen(craftsmen.length),
            style: type.label.copyWith(fontSize: 13, color: palette.textSubtle),
          ),
          const SizedBox(height: 6),
          if (craftsmen.isEmpty)
            Text(
              PlanStrings.selectAtLeastOne,
              style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
            ),
          for (final c in craftsmen)
            Padding(
              key: ValueKey(c.id),
              padding: const EdgeInsets.only(bottom: 8),
              child: Entrance.pop(
                child: SurfaceCard(
                  radius: 14,
                  padding: const EdgeInsets.fromLTRB(12, 6, 4, 6),
                  child: Row(
                    children: [
                      Icon(Icons.person_outline_rounded, size: 18, color: palette.primary),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          [c.name, ?c.mainSkill].join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.label.copyWith(color: palette.textStrong),
                        ),
                      ),
                      IconButton(
                        tooltip: 'Remove ${c.name}',
                        onPressed: () => ref.read(planFlowProvider.notifier).toggleCraftsman(c),
                        icon: Icon(Icons.close_rounded, size: 18, color: palette.textSubtle),
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// Figma "Availability for quote": parts the plan found listings for, and parts it did not.
class _Availability extends StatelessWidget {
  const _Availability({required this.plan});

  final PlanResult? plan;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final p = plan;
    final found = {
      for (final s in p?.sources ?? const <PlanSource>[]) ...s.parts.map((x) => x.name),
    };
    final missing = {
      for (final m in p?.missing ?? const <MissingMaterial>[]) ...m.parts.map((x) => x.name),
    };
    return SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(13),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (found.isNotEmpty)
            Text(
              PlanStrings.availableLine(found.join(', ')),
              style: type.label.copyWith(color: palette.primary),
            ),
          if (missing.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(
              PlanStrings.missingLine(missing.join(', ')),
              style: type.label.copyWith(color: palette.accent),
            ),
          ],
          const SizedBox(height: 6),
          Text(
            PlanStrings.discussAlternatives,
            style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
          ),
        ],
      ),
    );
  }
}
