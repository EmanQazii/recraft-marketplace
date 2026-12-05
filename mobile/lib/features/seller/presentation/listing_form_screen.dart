import 'dart:async';

import 'package:flutter/material.dart' hide MaterialType;
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/form_section.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/feedback/option_sheet.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/forms/select_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/media/photo_picker.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../explore/application/explore_providers.dart';
import '../../explore/domain/common.dart';
import '../../explore/domain/material.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../application/seller_providers.dart';
import '../data/seller_repository.dart';
import '../domain/seller_listing.dart';
import '../seller_strings.dart';
import 'widgets/listing_preview_sheet.dart';

/// Figma "ReCraft · Create/Edit Material Listing" (183:1860), sent as `POST /listings` or
/// `PUT /listings/{id}`, then the photos, then `submit` for a draft. Mapped to the backend:
/// sizes are length × width × thickness in a unit the seller picks; quantity counts pieces
/// and the price is per piece; condition is the A/B/C grade; the pickup point comes from the
/// seller profile.
class ListingFormScreen extends ConsumerWidget {
  const ListingFormScreen({super.key, this.id});

  /// Null to create a listing.
  final int? id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (id == null) return const _ListingForm();
    final listing = ref.watch(sellerListingProvider(id!));
    return switch (listing) {
      AsyncData(:final value) => _ListingForm(existing: value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(sellerListingProvider(id!)),
      ),
      _ => const Scaffold(
        appBar: AppHeaderBar(title: SellerStrings.editTitle),
        body: Padding(
          padding: EdgeInsets.all(AppSpacing.pageGutter),
          child: Column(
            children: [
              Skeleton(height: 150, radius: 15),
              SizedBox(height: 14),
              Skeleton(height: 260, radius: 15),
            ],
          ),
        ),
      ),
    };
  }
}

class _ListingForm extends ConsumerStatefulWidget {
  const _ListingForm({this.existing});

  final SellerListing? existing;

  @override
  ConsumerState<_ListingForm> createState() => _ListingFormState();
}

class _ListingFormState extends ConsumerState<_ListingForm> with FormSubmitter {
  late final SellerListing? _start = widget.existing;
  late final _title = TextEditingController(text: _start?.title);
  late final _description = TextEditingController(text: _start?.description);
  late final _length = TextEditingController(text: _start?.lengthMm.toString());
  late final _width = TextEditingController(text: _start?.widthMm.toString());
  late final _thickness = TextEditingController(text: _start?.thicknessMm.toString());
  late final _quantity = TextEditingController(text: _start?.quantity.toString());
  late final _price = TextEditingController(text: _start?.price.toString());
  late final _colour = TextEditingController(text: _start?.colour);
  late final _finish = TextEditingController(text: _start?.finish);

  // An existing listing's sizes are shown exactly, in millimetres.
  late SizeUnit _unit = _start == null ? SizeUnit.inch : SizeUnit.mm;
  late int? _typeId = _start?.materialTypeId;
  late Grade? _grade = _start?.grade;
  late bool? _delivery = _start?.deliveryAvailable;
  late List<FormPhoto> _photos = [
    for (final p in _start?.photos ?? const <Photo>[]) UploadedPhoto(id: p.id, url: p.thumbUrl),
  ];

  /// Set once the listing exists, so a retry after a failed step updates it instead of
  /// creating a second one.
  late int? _savedId = _start?.id;
  late Set<int> _uploaded = {for (final p in _start?.photos ?? const <Photo>[]) p.id};

  bool get _editing => _start != null;

  @override
  void dispose() {
    for (final c in [
      _title,
      _description,
      _length,
      _width,
      _thickness,
      _quantity,
      _price,
      _colour,
      _finish,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  // ---------- pickers ----------

  String? _typeLabel(List<MaterialCategory> catalogue) {
    if (_typeId == null) return null;
    for (final c in catalogue) {
      for (final t in c.types) {
        if (t.id == _typeId) return t.name == c.name ? c.name : '${c.name} · ${t.name}';
      }
    }
    return _start?.materialTypeId == _typeId ? _start?.materialTypeName : null;
  }

  Future<void> _pickType(List<MaterialCategory> catalogue) async {
    final categories = catalogue.where((c) => c.types.isNotEmpty).toList();
    final category = await showOptionSheet<MaterialCategory>(
      context,
      title: SellerStrings.category.replaceAll(' *', ''),
      options: [
        for (final c in categories)
          SheetOption(value: c, label: c.name, selected: c.types.any((t) => t.id == _typeId)),
      ],
    );
    if (category == null || !mounted) return;
    final type = category.types.length == 1
        ? category.types.single
        : await showOptionSheet<MaterialType>(
            context,
            title: category.name,
            options: [
              for (final t in category.types)
                SheetOption(value: t, label: t.name, selected: t.id == _typeId),
            ],
          );
    if (type != null) {
      setState(() => _typeId = type.id);
      clearFieldError('material_type_id');
    }
  }

  Future<void> _pickGrade() async {
    final grade = await showOptionSheet<Grade>(
      context,
      title: SellerStrings.conditionTitle,
      options: [
        for (final g in Grade.values)
          SheetOption(
            value: g,
            label: g.label,
            detail: SellerStrings.gradeDetail(g.code),
            selected: g == _grade,
          ),
      ],
    );
    if (grade != null) setState(() => _grade = grade);
  }

  /// Switching the unit converts what was typed, so the sizes stay the same.
  void _setUnit(SizeUnit unit) {
    double thicknessMm(SizeUnit u) => u.thicknessApi == 'in' ? 25.4 : 1;
    void convert(TextEditingController c, double from, double to) {
      final value = double.tryParse(c.text.trim());
      if (value != null) c.text = _number(value * from / to);
    }

    convert(_length, _unit.millimetres, unit.millimetres);
    convert(_width, _unit.millimetres, unit.millimetres);
    convert(_thickness, thicknessMm(_unit), thicknessMm(unit));
    setState(() => _unit = unit);
  }

  static String _number(double v) {
    final rounded = (v * 100).round() / 100;
    return rounded == rounded.roundToDouble() ? rounded.toStringAsFixed(0) : rounded.toString();
  }

  // ---------- saving ----------

  String? _text(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();

  ListingInput _input(bool delivery) => ListingInput(
    materialTypeId: _typeId!,
    title: _title.text.trim(),
    description: _text(_description),
    length: double.parse(_length.text.trim()),
    width: double.parse(_width.text.trim()),
    thickness: double.parse(_thickness.text.trim()),
    unit: _unit,
    quantity: int.parse(_quantity.text.trim()),
    grade: _grade!,
    colour: _text(_colour),
    finish: _text(_finish),
    price: int.parse(_price.text.trim()),
    deliveryAvailable: delivery,
  );

  Future<void> _preview(bool delivery) async {
    if (!(formKey.currentState?.validate() ?? false)) {
      await submitForm(() async {}); // marks the failure: shake and live validation
      if (!mounted) return;
      await showMessageSheet(
        context,
        title: SellerStrings.requiredTitle,
        message: SellerStrings.requiredBody,
        actionLabel: SellerStrings.backToListing,
      );
      return;
    }
    final unit = _unit.label;
    final thicknessUnit = _unit.thicknessApi;
    final send = await showListingPreview(
      context,
      actionLabel: _editing && _start!.status != ListingStatus.draft
          ? SellerStrings.saveChanges
          : SellerStrings.submit,
      preview: ListingPreview(
        cover: _photos.firstOrNull,
        title: _title.text.trim(),
        price: int.tryParse(_price.text.trim()) ?? 0,
        description: _text(_description),
        delivery: delivery,
        specs: [
          SellerStrings.sizesLine(
            _length.text.trim(),
            _width.text.trim(),
            _thickness.text.trim(),
            unit,
            thicknessUnit,
          ),
          SellerStrings.available(int.tryParse(_quantity.text.trim()) ?? 0),
          ?_grade?.label,
        ].join(' · '),
      ),
    );
    if (send && mounted) await _save(delivery);
  }

  Future<void> _save(bool delivery) => submitForm(() async {
    final repository = ref.read(sellerRepositoryProvider);
    final input = _input(delivery);
    var listing = _savedId == null
        ? await repository.create(input)
        : await repository.update(_savedId!, input);
    _savedId = listing.id;

    final kept = {for (final p in _photos.whereType<UploadedPhoto>()) p.id};
    for (final id in _uploaded.difference(kept)) {
      listing = await repository.removePhoto(listing.id, id);
    }
    var photosFailed = false;
    for (final p in _photos.whereType<PickedPhoto>()) {
      try {
        listing = await repository.addPhoto(listing.id, p.path);
      } on Object {
        photosFailed = true;
      }
    }
    // What is on the server now, so a retry neither re-uploads nor re-deletes.
    _uploaded = {for (final p in listing.photos) p.id};
    if (mounted) {
      setState(() {
        _photos = [for (final p in listing.photos) UploadedPhoto(id: p.id, url: p.thumbUrl)];
      });
    }
    ref.refreshListings();

    if (listing.can('submit') && listing.missingForSubmit.isEmpty) {
      listing = await repository.act(listing.id, 'submit');
      ref.refreshListings();
    }
    if (!mounted) return;
    unawaited(HapticFeedback.mediumImpact());
    final router = GoRouter.of(context);
    final (title, message) = switch (listing.status) {
      ListingStatus.pendingReview => (SellerStrings.submittedTitle, SellerStrings.submittedBody),
      ListingStatus.draft => (
        SellerStrings.draftTitle,
        SellerStrings.needs(listing.missingForSubmit),
      ),
      _ => (SellerStrings.savedTitle, SellerStrings.savedBody),
    };
    if (photosFailed) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text(SellerStrings.photosFailed)));
    }
    await showMessageSheet(
      context,
      icon: listing.status == ListingStatus.pendingReview
          ? Icons.schedule_rounded
          : Icons.check_rounded,
      title: title,
      message: message,
      actionLabel: SellerStrings.backToListings,
    );
    if (router.canPop()) router.pop();
  });

  // ---------- layout ----------

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final catalogue = ref.watch(materialCategoriesProvider).value ?? const <MaterialCategory>[];
    final profile = ref.watch(sellerProfileProvider).value;
    final delivery = _delivery ?? profile?.offersDelivery ?? false;
    final digits = [FilteringTextInputFormatter.digitsOnly];
    final decimals = [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))];
    String? positive(String? v) =>
        (double.tryParse(v?.trim() ?? '') ?? 0) > 0 ? null : SellerStrings.sizeRequired;

    final sections = <Widget>[
      FormSection(
        title: SellerStrings.photos,
        note: SellerStrings.photosNote,
        children: [
          FormField<int>(
            validator: (_) => _photos.isEmpty ? SellerStrings.photoRequired : null,
            builder: (state) => PhotoPicker(
              photos: _photos,
              addLabel: SellerStrings.addPhotos,
              coverLabel: SellerStrings.cover,
              errorText: state.errorText,
              onChanged: (p) {
                setState(() => _photos = p);
                state.didChange(p.length);
              },
            ),
          ),
        ],
      ),
      FormSection(
        title: SellerStrings.information,
        children: [
          AppTextField(
            label: SellerStrings.name,
            hint: SellerStrings.nameHint,
            controller: _title,
            textCapitalization: TextCapitalization.words,
            errorText: fieldError('title'),
            onChanged: (_) => clearFieldError('title'),
            validator: (v) => (v?.trim().length ?? 0) < 3 ? SellerStrings.nameRequired : null,
          ),
          SelectField(
            label: SellerStrings.category,
            hint: SellerStrings.categoryHint,
            value: _typeLabel(catalogue),
            requiredMessage: SellerStrings.categoryRequired,
            errorText: fieldError('material_type_id'),
            onTap: () => _pickType(catalogue),
          ),
          AppTextField(
            label: SellerStrings.description,
            hint: SellerStrings.descriptionHint,
            controller: _description,
            maxLines: null,
            minLines: 2,
            textCapitalization: TextCapitalization.sentences,
            errorText: fieldError('description'),
            validator: (v) =>
                (v?.trim().isEmpty ?? true) ? SellerStrings.descriptionRequired : null,
          ),
        ],
      ),
      FormSection(
        title: SellerStrings.specifications,
        note: _editing ? SellerStrings.reviewNote : null,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(SellerStrings.sizeUnit, style: type.label.copyWith(color: palette.primary)),
              const SizedBox(height: AppSpacing.xs),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final u in SizeUnit.values)
                    ChoicePill(label: u.label, selected: u == _unit, onTap: () => _setUnit(u)),
                ],
              ),
            ],
          ),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final (i, (c, label, field)) in [
                (_length, SellerStrings.length(_unit.label), 'length'),
                (_width, SellerStrings.width(_unit.label), 'width'),
                (_thickness, SellerStrings.thickness(_unit.thicknessApi), 'thickness'),
              ].indexed) ...[
                if (i > 0) const SizedBox(width: 8),
                Expanded(
                  child: AppTextField(
                    label: label,
                    controller: c,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    inputFormatters: decimals,
                    errorText: fieldError(field),
                    validator: positive,
                  ),
                ),
              ],
            ],
          ),
          Text(SellerStrings.sizesNote, style: type.micro.copyWith(color: palette.textSubtle)),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: AppTextField(
                  label: SellerStrings.quantity,
                  hint: SellerStrings.quantityHint,
                  controller: _quantity,
                  keyboardType: TextInputType.number,
                  inputFormatters: digits,
                  errorText: fieldError('quantity'),
                  validator: (v) => (int.tryParse(v?.trim() ?? '') ?? 0) < 1
                      ? SellerStrings.quantityRequired
                      : null,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: SelectField(
                  label: SellerStrings.condition,
                  hint: SellerStrings.conditionHint,
                  value: _grade?.label,
                  requiredMessage: SellerStrings.conditionRequired,
                  errorText: fieldError('grade'),
                  onTap: _pickGrade,
                ),
              ),
            ],
          ),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: AppTextField(
                  label: SellerStrings.colour,
                  hint: SellerStrings.colourHint,
                  controller: _colour,
                  textCapitalization: TextCapitalization.sentences,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: AppTextField(
                  label: SellerStrings.finish,
                  hint: SellerStrings.finishHint,
                  controller: _finish,
                  textCapitalization: TextCapitalization.sentences,
                ),
              ),
            ],
          ),
        ],
      ),
      FormSection(
        title: SellerStrings.pricing,
        children: [
          AppTextField(
            label: SellerStrings.price,
            hint: '0',
            controller: _price,
            keyboardType: TextInputType.number,
            inputFormatters: digits,
            errorText: fieldError('price'),
            validator: (v) =>
                int.tryParse(v?.trim() ?? '') == null ? SellerStrings.priceRequired : null,
          ),
          _PickupPoint(place: profile?.place, known: profile == null || profile.hasLocation),
        ],
      ),
      FormSection(
        title: SellerStrings.delivery,
        children: [
          _DeliveryToggle(value: delivery, onChanged: (v) => setState(() => _delivery = v)),
          const _PickupTerms(),
        ],
      ),
      const SizedBox(height: AppSpacing.md),
    ];

    return Scaffold(
      appBar: AppHeaderBar(title: _editing ? SellerStrings.editTitle : SellerStrings.createTitle),
      body: Form(
        key: formKey,
        autovalidateMode: autovalidate,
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
                padding: const EdgeInsets.only(bottom: 14),
                child: Entrance(delay: AppMotion.staggered(i), child: s),
              ),
          ],
        ),
      ),
      bottomNavigationBar: BottomActionArea(
        above: FormBanner(message: formError),
        child: Shake(
          trigger: failedAttempts,
          child: AppButton.secondary(
            label: SellerStrings.preview,
            loading: submitting,
            onPressed: () => _preview(delivery),
          ),
        ),
      ),
    );
  }
}

/// The seller profile's pickup point, which every listing uses.
class _PickupPoint extends StatelessWidget {
  const _PickupPoint({required this.place, required this.known});

  final String? place;
  final bool known;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(SellerStrings.pickupLocation, style: type.label.copyWith(color: palette.primary)),
        const SizedBox(height: AppSpacing.xs),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: palette.background,
            borderRadius: BorderRadius.circular(AppRadii.field),
            border: Border.all(color: known ? palette.line : palette.danger),
          ),
          child: Row(
            children: [
              Icon(Icons.location_on_outlined, size: 20, color: palette.textStrong),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (place != null)
                      Text(place!, style: type.body.copyWith(color: palette.textStrong)),
                    Text(
                      known ? SellerStrings.pickupFromProfile : SellerStrings.noPickupLocation,
                      style: type.micro.copyWith(
                        color: known ? palette.textSubtle : palette.danger,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

/// Figma "Delivery available" toggle row.
class _DeliveryToggle extends StatelessWidget {
  const _DeliveryToggle({required this.value, required this.onChanged});

  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Material(
      color: palette.background,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(11),
        side: BorderSide(color: palette.line),
      ),
      child: SwitchListTile.adaptive(
        value: value,
        onChanged: onChanged,
        activeTrackColor: palette.primary,
        contentPadding: const EdgeInsets.symmetric(horizontal: 10),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
        title: Text(
          SellerStrings.deliveryAvailable,
          style: type.label.copyWith(color: palette.textStrong),
        ),
        subtitle: Text(
          SellerStrings.deliveryNote,
          style: type.micro.copyWith(color: palette.textSubtle),
        ),
      ),
    );
  }
}

/// Figma "Self-pickup available": always offered.
class _PickupTerms extends StatelessWidget {
  const _PickupTerms();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: palette.background,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: palette.line),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.check_rounded, size: 18, color: palette.primary),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  SellerStrings.pickupAvailable,
                  style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
                ),
                const SizedBox(height: 4),
                Text(
                  SellerStrings.pickupTerms,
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
