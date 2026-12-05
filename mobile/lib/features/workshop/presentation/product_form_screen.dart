import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/form_section.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/feedback/option_sheet.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/forms/select_field.dart';
import '../../../core/widgets/forms/switch_row.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/media/photo_picker.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/application/explore_providers.dart';
import '../../explore/domain/common.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../../seller/domain/seller_listing.dart';
import '../../seller/presentation/widgets/listing_preview_sheet.dart';
import '../../seller/seller_strings.dart';
import '../application/workshop_providers.dart';
import '../data/showcase_repository.dart';
import '../domain/showcase.dart';
import '../workshop_strings.dart';

/// Figma "ReCraft · Create/Edit Product Listing" (183:1895), moved to the Craftsman
/// Workspace. Sent as `POST`/`PUT /products`, then the photos, then `submit` for a draft.
/// Sizes are optional and entered in cm (the backend stores whole mm); there is no "main
/// material" field because the backend has none.
class ProductFormScreen extends ConsumerWidget {
  const ProductFormScreen({super.key, this.id});

  final int? id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (id == null) return const _ProductForm();
    final product = ref.watch(myProductProvider(id!));
    return switch (product) {
      AsyncData(:final value) => _ProductForm(existing: value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(myProductProvider(id!)),
      ),
      _ => const Scaffold(
        appBar: AppHeaderBar(title: WorkshopStrings.editProduct),
        body: Padding(
          padding: EdgeInsets.all(AppSpacing.pageGutter),
          child: Skeleton(height: 300, radius: 15),
        ),
      ),
    };
  }
}

class _ProductForm extends ConsumerStatefulWidget {
  const _ProductForm({this.existing});

  final CraftsmanProduct? existing;

  @override
  ConsumerState<_ProductForm> createState() => _ProductFormState();
}

class _ProductFormState extends ConsumerState<_ProductForm> with FormSubmitter {
  late final CraftsmanProduct? _start = widget.existing;
  static String? _cm(int? mm) => mm == null ? null : _trim(mm / 10);
  static String _trim(double v) =>
      v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toStringAsFixed(1);

  late final _title = TextEditingController(text: _start?.title);
  late final _description = TextEditingController(text: _start?.description);
  late final _length = TextEditingController(text: _cm(_start?.lengthMm));
  late final _width = TextEditingController(text: _cm(_start?.widthMm));
  late final _height = TextEditingController(text: _cm(_start?.heightMm));
  late final _weight = TextEditingController(text: _start?.weightKg?.toString());
  late final _price = TextEditingController(text: _start?.price.toString());
  late final _quantity = TextEditingController(text: _start?.quantity.toString());
  late int? _categoryId = _start?.categoryId;
  late bool _delivery = _start?.deliveryAvailable ?? false;
  late List<FormPhoto> _photos = [
    for (final p in _start?.photos ?? const <Photo>[]) UploadedPhoto(id: p.id, url: p.thumbUrl),
  ];
  late int? _savedId = _start?.id;
  late Set<int> _uploaded = {for (final p in _start?.photos ?? const <Photo>[]) p.id};

  bool get _editing => _start != null;

  @override
  void dispose() {
    for (final c in [_title, _description, _length, _width, _height, _weight, _price, _quantity]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _pickCategory(List<Category> categories) async {
    final id = await showOptionSheet<int>(
      context,
      title: SellerStrings.category.replaceAll(' *', ''),
      options: [
        for (final c in categories)
          SheetOption(value: c.id, label: c.name, selected: c.id == _categoryId),
      ],
    );
    if (id != null) setState(() => _categoryId = id);
  }

  int? _mm(TextEditingController c) {
    final cm = double.tryParse(c.text.trim());
    return cm == null || cm <= 0 ? null : (cm * 10).round();
  }

  ProductInput get _input => ProductInput(
    categoryId: _categoryId!,
    title: _title.text.trim(),
    description: _description.text.trim().isEmpty ? null : _description.text.trim(),
    price: int.parse(_price.text.trim()),
    quantity: int.parse(_quantity.text.trim()),
    lengthMm: _mm(_length),
    widthMm: _mm(_width),
    heightMm: _mm(_height),
    weightKg: double.tryParse(_weight.text.trim()),
    deliveryAvailable: _delivery,
  );

  Future<void> _preview() async {
    if (!(formKey.currentState?.validate() ?? false)) {
      await submitForm(() async {});
      if (!mounted) return;
      await showMessageSheet(
        context,
        title: SellerStrings.requiredTitle,
        message: SellerStrings.requiredBody,
        actionLabel: SellerStrings.backToListing,
      );
      return;
    }
    final i = _input;
    final sizes = [i.lengthMm, i.widthMm, i.heightMm].whereType<int>().map((mm) => _trim(mm / 10));
    final send = await showListingPreview(
      context,
      actionLabel: _editing && _start!.status != ListingStatus.draft
          ? SellerStrings.saveChanges
          : SellerStrings.submit,
      preview: ListingPreview(
        cover: _photos.firstOrNull,
        title: i.title,
        price: Formats.money(i.price),
        description: i.description,
        delivery: i.deliveryAvailable,
        specs: [
          if (sizes.isNotEmpty) '${sizes.join(' × ')} cm',
          WorkshopStrings.inStock(i.quantity),
        ].join(' · '),
      ),
    );
    if (send && mounted) await _save();
  }

  Future<void> _save() => submitForm(() async {
    final repository = ref.read(showcaseRepositoryProvider);
    var product = _savedId == null
        ? await repository.createProduct(_input)
        : await repository.updateProduct(_savedId!, _input);
    _savedId = product.id;
    final kept = {for (final p in _photos.whereType<UploadedPhoto>()) p.id};
    for (final id in _uploaded.difference(kept)) {
      product = await repository.removeProductPhoto(product.id, id);
    }
    for (final p in _photos.whereType<PickedPhoto>()) {
      product = await repository.addProductPhoto(product.id, p.path);
    }
    _uploaded = {for (final p in product.photos) p.id};
    if (mounted) {
      setState(() {
        _photos = [for (final p in product.photos) UploadedPhoto(id: p.id, url: p.thumbUrl)];
      });
    }
    if (product.can('submit') && product.missingForSubmit.isEmpty) {
      product = await repository.actOnProduct(product.id, 'submit');
    }
    ref.refreshProducts();
    if (!mounted) return;
    unawaited(HapticFeedback.mediumImpact());
    final router = GoRouter.of(context);
    final (title, message) = switch (product.status) {
      ListingStatus.pendingReview => (SellerStrings.submittedTitle, SellerStrings.submittedBody),
      ListingStatus.draft => (
        SellerStrings.draftTitle,
        SellerStrings.needs(product.missingForSubmit),
      ),
      _ => (SellerStrings.savedTitle, SellerStrings.savedBody),
    };
    await showMessageSheet(
      context,
      icon: Icons.check_rounded,
      title: title,
      message: message,
      actionLabel: WorkshopStrings.done,
    );
    if (router.canPop()) router.pop();
  });

  @override
  Widget build(BuildContext context) {
    final categories = ref.watch(productCategoriesProvider).value ?? const <Category>[];
    final category =
        categories.where((c) => c.id == _categoryId).firstOrNull?.name ?? _start?.categoryName;
    final digits = [FilteringTextInputFormatter.digitsOnly];
    final decimals = [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))];
    final sections = <Widget>[
      FormSection(
        title: SellerStrings.photos,
        note: WorkshopStrings.productPhotosNote,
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
        title: WorkshopStrings.productInfo,
        children: [
          AppTextField(
            label: WorkshopStrings.productName,
            hint: WorkshopStrings.productNameHint,
            controller: _title,
            textCapitalization: TextCapitalization.words,
            errorText: fieldError('title'),
            validator: (v) => (v?.trim().length ?? 0) < 3 ? WorkshopStrings.nameRequired : null,
          ),
          SelectField(
            label: SellerStrings.category,
            hint: SellerStrings.categoryHint,
            value: category,
            requiredMessage: SellerStrings.categoryRequired,
            errorText: fieldError('category_id'),
            onTap: () => _pickCategory(categories),
          ),
          AppTextField(
            label: WorkshopStrings.productDescription,
            hint: WorkshopStrings.productDescriptionHint,
            controller: _description,
            maxLines: null,
            minLines: 2,
            textCapitalization: TextCapitalization.sentences,
            validator: (v) =>
                (v?.trim().isEmpty ?? true) ? WorkshopStrings.descriptionRequired : null,
          ),
        ],
      ),
      FormSection(
        title: WorkshopStrings.specifications,
        note: WorkshopStrings.dimensions,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final (i, (c, label)) in [
                (_length, WorkshopStrings.lengthCm),
                (_width, WorkshopStrings.widthCm),
                (_height, WorkshopStrings.heightCm),
              ].indexed) ...[
                if (i > 0) const SizedBox(width: 8),
                Expanded(
                  child: AppTextField(
                    label: label,
                    controller: c,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    inputFormatters: decimals,
                  ),
                ),
              ],
            ],
          ),
          AppTextField(
            label: WorkshopStrings.weight,
            controller: _weight,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            inputFormatters: decimals,
            errorText: fieldError('weight_kg'),
          ),
        ],
      ),
      FormSection(
        title: WorkshopStrings.pricing,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: AppTextField(
                  label: WorkshopStrings.price,
                  hint: '0',
                  controller: _price,
                  keyboardType: TextInputType.number,
                  inputFormatters: digits,
                  errorText: fieldError('price'),
                  validator: (v) =>
                      int.tryParse(v?.trim() ?? '') == null ? WorkshopStrings.priceRequired : null,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: AppTextField(
                  label: WorkshopStrings.quantity,
                  hint: '1',
                  controller: _quantity,
                  keyboardType: TextInputType.number,
                  inputFormatters: digits,
                  errorText: fieldError('quantity'),
                  validator: (v) => (int.tryParse(v?.trim() ?? '') ?? 0) < 1
                      ? WorkshopStrings.quantityRequired
                      : null,
                ),
              ),
            ],
          ),
          SwitchRow(
            title: WorkshopStrings.deliveryAvailable,
            subtitle: WorkshopStrings.deliveryNote,
            value: _delivery,
            onChanged: (v) => setState(() => _delivery = v),
          ),
        ],
      ),
      const SizedBox(height: AppSpacing.md),
    ];

    return Scaffold(
      appBar: AppHeaderBar(
        title: _editing ? WorkshopStrings.editProduct : WorkshopStrings.createProduct,
      ),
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
            label: WorkshopStrings.preview,
            loading: submitting,
            onPressed: _preview,
          ),
        ),
      ),
    );
  }
}
