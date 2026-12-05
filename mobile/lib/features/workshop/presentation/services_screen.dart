import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/selection_mark.dart';
import '../../explore/application/explore_providers.dart';
import '../../explore/domain/common.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../application/workshop_providers.dart';
import '../data/showcase_repository.dart';
import '../domain/showcase.dart';
import '../workshop_strings.dart';

/// Figma "ReCraft · Manage Services" (187:2398), saved as `PUT /craftsmen/me/services`: one
/// service per project category the craftsman ticks, with an optional description and, added
/// to the Figma frame, a starting price. Every category is listed, so the Figma "Add Another
/// Service" sheet (the same list) is not needed. Services without a category are kept.
class ServicesScreen extends ConsumerWidget {
  const ServicesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final services = ref.watch(servicesProvider);
    final categories = ref.watch(skillsProvider);
    return switch ((services, categories)) {
      (AsyncData(value: final s), AsyncData(value: final c)) => _ServicesForm(
        services: s,
        categories: c,
      ),
      (AsyncError(:final error), _) || (_, AsyncError(:final error)) => DetailPlaceholder(
        error: error,
        onRetry: () => ref
          ..invalidate(servicesProvider)
          ..invalidate(skillsProvider),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _ServicesForm extends ConsumerStatefulWidget {
  const _ServicesForm({required this.services, required this.categories});

  final List<ServiceOffer> services;
  final List<Category> categories;

  @override
  ConsumerState<_ServicesForm> createState() => _ServicesFormState();
}

class _Choice {
  _Choice(ServiceOffer? offer)
    : on = offer != null,
      description = TextEditingController(text: offer?.description),
      price = TextEditingController(text: offer?.basePrice?.toString());

  bool on;
  final TextEditingController description;
  final TextEditingController price;
}

class _ServicesFormState extends ConsumerState<_ServicesForm> with FormSubmitter {
  late final Map<int, _Choice> _choices = {
    for (final c in widget.categories)
      c.id: _Choice(widget.services.where((s) => s.categoryId == c.id).firstOrNull),
  };

  /// Services the app does not show (no category, or one no longer listed).
  late final List<ServiceOffer> _others = widget.services
      .where((s) => !_choices.containsKey(s.categoryId))
      .toList();

  @override
  void dispose() {
    for (final c in _choices.values) {
      c.description.dispose();
      c.price.dispose();
    }
    super.dispose();
  }

  Future<void> _save() => submitForm(() async {
    final router = GoRouter.of(context);
    String? text(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();
    final services = [
      for (final c in widget.categories)
        if (_choices[c.id]!.on)
          ServiceOffer(
            title: c.name,
            categoryId: c.id,
            description: text(_choices[c.id]!.description),
            basePrice: int.tryParse(_choices[c.id]!.price.text.trim()),
          ),
      ..._others,
    ];
    await ref.read(showcaseRepositoryProvider).setServices(services);
    ref.invalidate(servicesProvider);
    unawaited(HapticFeedback.mediumImpact());
    if (!mounted) return;
    await showMessageSheet(
      context,
      icon: Icons.check_rounded,
      title: WorkshopStrings.servicesSaved,
      message: WorkshopStrings.servicesSavedBody,
      actionLabel: WorkshopStrings.done,
    );
    if (router.canPop()) router.pop();
  });

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final sections = <Widget>[
      Text(WorkshopStrings.servicesIntro, style: type.note.copyWith(color: palette.textSubtle)),
      for (final c in widget.categories)
        _ServiceCard(
          name: c.name,
          choice: _choices[c.id]!,
          onToggle: () => setState(() => _choices[c.id]!.on = !_choices[c.id]!.on),
        ),
      if (_others.isNotEmpty)
        Text(
          WorkshopStrings.otherServices(_others.length),
          style: type.micro.copyWith(color: palette.textSubtle),
        ),
      const SizedBox(height: AppSpacing.md),
    ];
    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.servicesTitle),
      body: Form(
        key: formKey,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.pageGutter,
            AppSpacing.md,
            AppSpacing.pageGutter,
            0,
          ),
          children: [
            for (final (i, s) in sections.indexed)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Entrance(delay: AppMotion.staggered(i.clamp(0, 8)), child: s),
              ),
          ],
        ),
      ),
      bottomNavigationBar: BottomActionArea(
        above: FormBanner(message: formError),
        child: AppButton.primary(
          label: WorkshopStrings.saveChanges,
          loading: submitting,
          onPressed: _save,
        ),
      ),
    );
  }
}

/// Figma service card: a checkbox and name; ticked, it opens the description and price.
class _ServiceCard extends StatelessWidget {
  const _ServiceCard({required this.name, required this.choice, required this.onToggle});

  final String name;
  final _Choice choice;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      radius: 14,
      padding: EdgeInsets.zero,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            checked: choice.on,
            button: true,
            child: InkWell(
              onTap: onToggle,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(13, 13, 13, 13),
                child: Row(
                  children: [
                    SelectionMark(selected: choice.on, shape: SelectionShape.square),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        name,
                        style: type.label.copyWith(
                          fontSize: 15,
                          fontWeight: FontWeight.w600,
                          color: palette.textStrong,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          AnimatedSize(
            duration: AppMotion.medium,
            curve: AppMotion.emphasized,
            alignment: Alignment.topCenter,
            child: choice.on
                ? Padding(
                    padding: const EdgeInsets.fromLTRB(13, 0, 13, 13),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        AppTextField(
                          label: WorkshopStrings.serviceDescription,
                          hint: WorkshopStrings.serviceDescriptionHint,
                          controller: choice.description,
                          textCapitalization: TextCapitalization.sentences,
                        ),
                        const SizedBox(height: 10),
                        AppTextField(
                          label: WorkshopStrings.startingPrice,
                          controller: choice.price,
                          keyboardType: TextInputType.number,
                          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                        ),
                      ],
                    ),
                  )
                : const SizedBox(width: double.infinity),
          ),
        ],
      ),
    );
  }
}
