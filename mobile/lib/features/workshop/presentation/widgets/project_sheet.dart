import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/forms/form_submitter.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/form_banner.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../../../core/widgets/forms/select_field.dart';
import '../../../../core/widgets/media/photo_picker.dart';
import '../../../explore/application/explore_providers.dart';
import '../../../explore/domain/common.dart';
import '../../data/showcase_repository.dart';
import '../../domain/showcase.dart';
import '../../workshop_strings.dart';

/// Figma "Craftsman · Add Project" (187:3087): photos, title, category and description,
/// saved to the portfolio, then the photos uploaded. Also edits a project. Completes with
/// true once saved.
Future<bool> showProjectSheet(BuildContext context, {PortfolioItem? item}) async {
  final saved = await showModalBottomSheet<bool>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => _ProjectSheet(item: item),
  );
  return saved ?? false;
}

class _ProjectSheet extends ConsumerStatefulWidget {
  const _ProjectSheet({this.item});

  final PortfolioItem? item;

  @override
  ConsumerState<_ProjectSheet> createState() => _ProjectSheetState();
}

class _ProjectSheetState extends ConsumerState<_ProjectSheet> with FormSubmitter {
  late final _title = TextEditingController(text: widget.item?.title);
  late final _description = TextEditingController(text: widget.item?.description);
  late int? _categoryId = widget.item?.categoryId;
  late List<FormPhoto> _photos = [
    for (final p in widget.item?.photos ?? const <Photo>[])
      UploadedPhoto(id: p.id, url: p.thumbUrl),
  ];
  late int? _savedId = widget.item?.id;
  late Set<int> _uploaded = {for (final p in widget.item?.photos ?? const <Photo>[]) p.id};

  @override
  void dispose() {
    _title.dispose();
    _description.dispose();
    super.dispose();
  }

  Future<void> _pickCategory(List<Category> categories) async {
    final id = await showOptionSheet<int>(
      context,
      title: WorkshopStrings.category.replaceAll(' *', ''),
      options: [
        for (final c in categories)
          SheetOption(value: c.id, label: c.name, selected: c.id == _categoryId),
      ],
    );
    if (id != null) setState(() => _categoryId = id);
  }

  Future<void> _save() => submitForm(() async {
    final repository = ref.read(showcaseRepositoryProvider);
    final navigator = Navigator.of(context);
    final title = _title.text.trim();
    final description = _description.text.trim().isEmpty ? null : _description.text.trim();
    var item = _savedId == null
        ? await repository.addProject(
            title: title,
            description: description,
            categoryId: _categoryId,
          )
        : await repository.editProject(
            _savedId!,
            title: title,
            description: description,
            categoryId: _categoryId,
          );
    _savedId = item.id;
    final kept = {for (final p in _photos.whereType<UploadedPhoto>()) p.id};
    for (final id in _uploaded.difference(kept)) {
      item = await repository.removeProjectPhoto(item.id, id);
    }
    for (final p in _photos.whereType<PickedPhoto>()) {
      item = await repository.addProjectPhoto(item.id, p.path);
    }
    _uploaded = {for (final p in item.photos) p.id};
    _photos = [for (final p in item.photos) UploadedPhoto(id: p.id, url: p.thumbUrl)];
    navigator.pop(true);
  });

  @override
  Widget build(BuildContext context) {
    final categories = ref.watch(skillsProvider).value ?? const <Category>[];
    final category =
        categories.where((c) => c.id == _categoryId).firstOrNull?.name ?? widget.item?.categoryName;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.9),
        child: SafeArea(
          child: Form(
            key: formKey,
            autovalidateMode: autovalidate,
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.all(18),
              children: [
                SheetTitle(
                  widget.item == null ? WorkshopStrings.addProject : WorkshopStrings.editProject,
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  WorkshopStrings.projectPhotos,
                  style: context.type.label.copyWith(color: context.palette.primary),
                ),
                const SizedBox(height: AppSpacing.xs),
                FormField<int>(
                  validator: (_) => _photos.isEmpty ? WorkshopStrings.photoRequired : null,
                  builder: (state) => PhotoPicker(
                    photos: _photos,
                    addLabel: WorkshopStrings.addPhotos,
                    coverLabel: WorkshopStrings.cover,
                    max: 5,
                    errorText: state.errorText,
                    onChanged: (p) {
                      setState(() => _photos = p);
                      state.didChange(p.length);
                    },
                  ),
                ),
                const SizedBox(height: 14),
                AppTextField(
                  label: WorkshopStrings.projectTitle,
                  hint: WorkshopStrings.projectTitleHint,
                  controller: _title,
                  textCapitalization: TextCapitalization.sentences,
                  errorText: fieldError('title'),
                  validator: (v) =>
                      (v?.trim().length ?? 0) < 2 ? WorkshopStrings.titleRequired : null,
                ),
                const SizedBox(height: 14),
                SelectField(
                  label: WorkshopStrings.category,
                  hint: WorkshopStrings.categoryHint,
                  value: category,
                  requiredMessage: WorkshopStrings.categoryRequired,
                  onTap: () => _pickCategory(categories),
                ),
                const SizedBox(height: 14),
                AppTextField(
                  label: WorkshopStrings.projectDescription,
                  hint: WorkshopStrings.projectDescriptionHint,
                  controller: _description,
                  maxLines: null,
                  minLines: 2,
                  textCapitalization: TextCapitalization.sentences,
                ),
                const SizedBox(height: AppSpacing.md),
                FormBanner(message: formError),
                AppButton.primary(
                  label: WorkshopStrings.saveProject,
                  loading: submitting,
                  onPressed: _save,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
