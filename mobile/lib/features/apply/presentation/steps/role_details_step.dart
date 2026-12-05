import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/buttons/app_text_link.dart';
import '../../../../core/widgets/cards/form_section.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../../../core/widgets/media/photo_picker.dart';
import '../../../../core/widgets/selection/choice_pill.dart';
import '../../../explore/application/explore_providers.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';
import '../widgets/step_intro.dart';

/// Figma "Provider application · 4 Role details", for the roles chosen. The seller gives the
/// business name; the craftsman the name buyers see, specializations (project categories),
/// experience, a description and photos of previous work, which go to the portfolio.
///
/// Left out: the seller's description, "What do you intend to sell?" and supporting photos,
/// which the backend does not store.
class RoleDetailsStep extends ConsumerWidget {
  const RoleDetailsStep({super.key, required this.form});

  final ApplicationForm form;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final sections = <Widget>[
      if (form.forSeller)
        FormSection(
          title: ApplyStrings.sellerInformation,
          children: [
            AppTextField(
              label: ApplyStrings.businessName,
              hint: ApplyStrings.businessNameHint,
              controller: form.businessName,
              textCapitalization: TextCapitalization.words,
              validator: _name,
            ),
          ],
        ),
      if (form.forCraftsman)
        FormSection(
          title: ApplyStrings.craftsmanInformation,
          children: [
            AppTextField(
              label: ApplyStrings.displayName,
              hint: ApplyStrings.displayNameHint,
              controller: form.displayName,
              textCapitalization: TextCapitalization.words,
              validator: _name,
            ),
            _Specializations(form: form),
            AppTextField(
              label: ApplyStrings.years,
              hint: ApplyStrings.yearsHint,
              controller: form.years,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly],
              validator: (v) {
                if (v == null || v.trim().isEmpty) return null;
                final n = int.tryParse(v.trim());
                return n == null || n > 80 ? ApplyStrings.yearsInvalid : null;
              },
            ),
            AppTextField(
              label: ApplyStrings.about,
              hint: ApplyStrings.aboutHint,
              controller: form.bio,
              maxLines: null,
              minLines: 3,
              textCapitalization: TextCapitalization.sentences,
            ),
            _WorkPhotos(form: form),
          ],
        ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const StepIntro(title: ApplyStrings.roleDetailsTitle, body: ApplyStrings.roleDetailsBody),
        for (final (i, s) in sections.indexed) ...[
          const SizedBox(height: 14),
          Entrance(delay: AppMotion.staggered(i + 1), child: s),
        ],
      ],
    );
  }

  static String? _name(String? v) => (v?.trim().length ?? 0) < 2 ? ApplyStrings.nameRequired : null;
}

/// "Specializations · Select all that apply": a pill per project category.
class _Specializations extends ConsumerWidget {
  const _Specializations({required this.form});

  final ApplicationForm form;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final categories = ref.watch(skillsProvider);
    return FormField<int>(
      validator: (_) => form.skills.isEmpty ? ApplyStrings.specializationsRequired : null,
      builder: (field) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(ApplyStrings.specializations, style: type.label.copyWith(color: palette.primary)),
          const SizedBox(height: 4),
          Text(
            ApplyStrings.specializationsNote,
            style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
          ),
          const SizedBox(height: 8),
          switch (categories) {
            AsyncData(:final value) => Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final c in value)
                  ChoicePill(
                    label: c.name,
                    selected: form.skills.contains(c.id),
                    onTap: () {
                      form.toggleSkill(c.id);
                      field.didChange(form.skills.length);
                    },
                  ),
              ],
            ),
            AsyncError() => AppTextLink(
              label: ApplyStrings.retry,
              onPressed: () => ref.invalidate(skillsProvider),
            ),
            _ => const Padding(
              padding: EdgeInsets.all(8),
              child: Center(child: CircularProgressIndicator()),
            ),
          },
          if (field.errorText != null) ...[
            const SizedBox(height: 6),
            Text(field.errorText!, style: type.note.copyWith(color: palette.danger)),
          ],
        ],
      ),
    );
  }
}

/// "Previous Work Photos": required unless the portfolio already has a photo.
class _WorkPhotos extends StatelessWidget {
  const _WorkPhotos({required this.form});

  final ApplicationForm form;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final required = form.needsWorkPhotos;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          required ? ApplyStrings.workPhotos : ApplyStrings.workPhotosOptional,
          style: type.headline.copyWith(fontSize: 17, color: palette.textStrong),
        ),
        const SizedBox(height: 4),
        Text(
          required ? ApplyStrings.workPhotosNote : ApplyStrings.workPhotosHave,
          style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
        ),
        const SizedBox(height: 8),
        FormField<int>(
          validator: (_) =>
              required && form.workPhotos.isEmpty ? ApplyStrings.workPhotoRequired : null,
          builder: (field) => PhotoPicker(
            photos: form.workPhotos,
            addLabel: ApplyStrings.addPhotos,
            coverLabel: ApplyStrings.cover,
            max: 5,
            errorText: field.errorText,
            onChanged: (photos) {
              form.setWorkPhotos(photos);
              field.didChange(photos.length);
            },
          ),
        ),
      ],
    );
  }
}
