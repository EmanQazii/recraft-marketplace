import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/forms/consent_field.dart';
import '../../../auth/application/session_controller.dart';
import '../../../explore/application/explore_providers.dart';
import '../../../explore/domain/common.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';
import '../widgets/step_intro.dart';

/// Figma "Provider application · 5 Review and submit": a card per step with Edit, then the
/// confirmation box. Identity verification is left out (see the details step).
class ReviewStep extends ConsumerWidget {
  const ReviewStep({super.key, required this.form, required this.onEdit});

  final ApplicationForm form;

  /// Goes back to the step at this index.
  final ValueChanged<int> onEdit;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).value;
    final categories = {
      for (final c in ref.watch(skillsProvider).value ?? const <Category>[]) c.id: c.name,
    };
    final d = form.delivery;
    final place = [
      form.address.text.trim(),
      form.city.text.trim(),
    ].where((p) => p.isNotEmpty).join(', ');
    final cards = <Widget>[
      _ReviewCard(
        title: ApplyStrings.selectedRole,
        onEdit: () => onEdit(0),
        lines: [
          _Line([for (final k in form.roles) ApplyStrings.roleName(k)].join(' and '), strong: true),
        ],
      ),
      _ReviewCard(
        title: ApplyStrings.detailsTitle,
        onEdit: () => onEdit(1),
        lines: [
          _Line(user?.fullName ?? '', strong: true),
          _Line(user?.phone ?? ''),
          _Line(user?.email ?? ''),
          _Line(place.isEmpty ? ApplyStrings.notSet : place),
          if (form.pinSource != null)
            _Line(switch (form.pinSource!) {
              PinSource.device => ApplyStrings.pinFromDevice,
              PinSource.city => ApplyStrings.pinFromCity(form.city.text.trim()),
              PinSource.profile => ApplyStrings.pinSaved,
            }, done: true),
          _Line(
            d.offersDelivery
                ? ApplyStrings.deliveryLine(d.radiusKm ?? 0, d.baseFee ?? 0, d.feePerKm ?? 0)
                : ApplyStrings.noDelivery,
          ),
        ],
      ),
      if (form.forSeller)
        _ReviewCard(
          title: ApplyStrings.sellerInformation,
          onEdit: () => onEdit(2),
          lines: [_Line(form.businessName.text.trim(), strong: true)],
        ),
      if (form.forCraftsman)
        _ReviewCard(
          title: ApplyStrings.craftsmanInformation,
          onEdit: () => onEdit(2),
          lines: [
            _Line(form.displayName.text.trim(), strong: true),
            if (form.yearsExperience != null) _Line(ApplyStrings.yearsLine(form.yearsExperience!)),
            if (form.bio.text.trim().isNotEmpty) _Line(form.bio.text.trim()),
            if (form.workPhotos.isNotEmpty)
              _Line(ApplyStrings.photosLine(form.workPhotos.length), done: true)
            else if (form.seed.hasWorkPhotos)
              const _Line(ApplyStrings.portfolioReady, done: true),
          ],
          footer: Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final id in form.skills)
                if (categories[id] != null) StatusBadge(label: categories[id]!),
            ],
          ),
        ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const StepIntro(title: ApplyStrings.reviewTitle, body: ApplyStrings.reviewBody),
        for (final (i, c) in cards.indexed) ...[
          const SizedBox(height: 18),
          Entrance(delay: AppMotion.staggered(i + 1), child: c),
        ],
        const SizedBox(height: 18),
        ConsentField(
          parts: const [ConsentPart(ApplyStrings.confirm)],
          requiredMessage: ApplyStrings.confirmRequired,
        ),
      ],
    );
  }
}

class _Line {
  const _Line(this.text, {this.strong = false, this.done = false});

  final String text;
  final bool strong;

  /// A completed item ("Pin set…", "photos to upload"), in olive.
  final bool done;
}

class _ReviewCard extends StatelessWidget {
  const _ReviewCard({required this.title, required this.onEdit, required this.lines, this.footer});

  final String title;
  final VoidCallback onEdit;
  final List<_Line> lines;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      padding: const EdgeInsets.fromLTRB(15, 10, 6, 15),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: type.headline.copyWith(fontSize: 17, color: palette.textStrong),
                ),
              ),
              TextButton(
                onPressed: onEdit,
                style: TextButton.styleFrom(
                  foregroundColor: palette.primary,
                  minimumSize: const Size(44, 44),
                  textStyle: type.note.copyWith(fontSize: 13, fontWeight: FontWeight.w500),
                ),
                child: const Text(ApplyStrings.edit),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Padding(
            padding: const EdgeInsets.only(right: 9),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (final l in lines)
                  Padding(
                    padding: const EdgeInsets.only(top: 5),
                    child: Text(
                      l.text,
                      style: l.strong
                          ? type.bodySmall.copyWith(
                              fontWeight: FontWeight.w500,
                              color: palette.textStrong,
                            )
                          : type.note.copyWith(
                              color: l.done ? palette.primary : palette.textSubtle,
                            ),
                    ),
                  ),
                if (footer != null) ...[const SizedBox(height: 10), footer!],
              ],
            ),
          ),
        ],
      ),
    );
  }
}
