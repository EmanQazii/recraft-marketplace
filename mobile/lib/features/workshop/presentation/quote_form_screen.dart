import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/form_section.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/media/image_thumb.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/selection_mark.dart';
import '../../explore/domain/common.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../../plan/domain/quote_request.dart';
import '../application/workshop_providers.dart';
import '../data/workshop_repository.dart';
import '../domain/quote_draft.dart';
import '../domain/workshop_request.dart';
import '../workshop_strings.dart';

/// Figma "ReCraft · Submit a Quote" (187:2451), sent as `POST /requests/{id}/quotes`. The
/// form starts from `GET /requests/{id}/quote-draft`: the labour fee from the craftsman's
/// rate, the material lines planned to their workshop, extras and the delivery fee. Added to
/// the Figma form: the lines themselves, collect or deliver, offcut consent and the total.
class QuoteFormScreen extends ConsumerWidget {
  const QuoteFormScreen({super.key, required this.requestId});

  final int requestId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final request = ref.watch(workshopRequestProvider(requestId));
    final draft = ref.watch(quoteDraftProvider(requestId));
    return switch ((request, draft)) {
      (AsyncData(value: final r), AsyncData(value: final d)) => _QuoteForm(request: r, draft: d),
      (AsyncError(:final error), _) || (_, AsyncError(:final error)) => DetailPlaceholder(
        error: error,
        onRetry: () => ref
          ..invalidate(workshopRequestProvider(requestId))
          ..invalidate(quoteDraftProvider(requestId)),
      ),
      _ => const DetailPlaceholder(),
    };
  }
}

class _QuoteForm extends ConsumerStatefulWidget {
  const _QuoteForm({required this.request, required this.draft});

  final QuoteRequest request;
  final QuoteDraft draft;

  @override
  ConsumerState<_QuoteForm> createState() => _QuoteFormState();
}

class _QuoteFormState extends ConsumerState<_QuoteForm> with FormSubmitter {
  late final _previous = widget.request.myInvitation?.quote;
  late final _labour = TextEditingController(
    text: '${_previous?.labourFee ?? widget.draft.labourFee ?? ''}',
  );
  late final _days = TextEditingController(text: _previous?.timelineDays.toString());
  late final _deliveryFee = TextEditingController(
    text: '${_previous?.deliveryFee ?? widget.draft.deliveryFee}',
  );
  late final _notes = TextEditingController(text: _previous?.notes);
  late final _arrangements = MaterialArrangement.allowedFor(widget.request.materialMode);
  late MaterialArrangement _arrangement = _arrangements.last;
  late bool _delivers = _previous?.delivers ?? widget.draft.delivers;
  bool _offcuts = false;

  @override
  void initState() {
    super.initState();
    for (final c in [_labour, _deliveryFee]) {
      c.addListener(() => setState(() {}));
    }
  }

  @override
  void dispose() {
    for (final c in [_labour, _days, _deliveryFee, _notes]) {
      c.dispose();
    }
    super.dispose();
  }

  QuoteInput get _input => QuoteInput.from(
    widget.draft,
    arrangement: _arrangement,
    labourFee: int.tryParse(_labour.text.trim()) ?? 0,
    delivers: _delivers,
    deliveryFee: int.tryParse(_deliveryFee.text.trim()) ?? 0,
    timelineDays: int.tryParse(_days.text.trim()) ?? 1,
    offcutConsent: _offcuts,
    notes: _notes.text.trim().isEmpty ? null : _notes.text.trim(),
  );

  Future<void> _send() => submitForm(() async {
    final router = GoRouter.of(context);
    await ref.read(workshopRepositoryProvider).submitQuote(widget.request.id, _input);
    ref.refreshRequests();
    unawaited(HapticFeedback.mediumImpact());
    if (!mounted) return;
    await showMessageSheet(
      context,
      icon: Icons.send_rounded,
      title: WorkshopStrings.quoteSentTitle,
      message: WorkshopStrings.quoteSentBody,
      actionLabel: WorkshopStrings.backToRequests,
    );
    if (router.canPop()) router.pop();
  });

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final r = widget.request;
    final input = _input;
    final digits = [FilteringTextInputFormatter.digitsOnly];

    final sections = <Widget>[
      SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.all(12),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ImageThumb(url: r.photos.firstOrNull?.thumbUrl, size: 88, icon: Icons.chair_outlined),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    r.title,
                    style: type.headline.copyWith(fontSize: 20, color: palette.textStrong),
                  ),
                  if (r.sizesLine != null)
                    Text(
                      r.sizesLine!,
                      style: type.label.copyWith(
                        fontWeight: FontWeight.w600,
                        color: palette.primary,
                      ),
                    ),
                  if (r.availability != null)
                    Text(r.availability!, style: type.micro.copyWith(color: palette.textSubtle)),
                ],
              ),
            ),
          ],
        ),
      ),
      SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AppTextField(
              label: WorkshopStrings.labourFee,
              controller: _labour,
              keyboardType: TextInputType.number,
              inputFormatters: digits,
              errorText: fieldError('labour_fee'),
              validator: (v) =>
                  int.tryParse(v?.trim() ?? '') == null ? WorkshopStrings.labourRequired : null,
            ),
            if (widget.draft.labourNote.isNotEmpty) ...[
              const SizedBox(height: 4),
              Text(widget.draft.labourNote, style: type.micro.copyWith(color: palette.textSubtle)),
            ],
            const SizedBox(height: 14),
            AppTextField(
              label: WorkshopStrings.timeline,
              hint: WorkshopStrings.timelineHint,
              controller: _days,
              keyboardType: TextInputType.number,
              inputFormatters: digits,
              errorText: fieldError('timeline_days'),
              validator: (v) {
                final days = int.tryParse(v?.trim() ?? '') ?? 0;
                return days < 1 || days > 365 ? WorkshopStrings.timelineRequired : null;
              },
            ),
          ],
        ),
      ),
      FormSection(
        title: WorkshopStrings.arrangement,
        children: [
          for (final a in _arrangements)
            _RadioRow(
              label: a.label,
              selected: a == _arrangement,
              onTap: () => setState(() => _arrangement = a),
            ),
          if (input.materials.isNotEmpty || input.extras.isNotEmpty)
            _Lines(materials: input.materials, extras: input.extras),
        ],
      ),
      FormSection(
        title: WorkshopStrings.handover,
        children: [
          _RadioRow(
            label: WorkshopStrings.buyerCollects,
            selected: !_delivers,
            onTap: () => setState(() => _delivers = false),
          ),
          _RadioRow(
            label: WorkshopStrings.iDeliver,
            selected: _delivers,
            onTap: () => setState(() => _delivers = true),
          ),
          if (_delivers) ...[
            AppTextField(
              label: WorkshopStrings.deliveryFee,
              controller: _deliveryFee,
              keyboardType: TextInputType.number,
              inputFormatters: digits,
              errorText: fieldError('delivery_fee'),
            ),
            if (widget.draft.deliveryNote.isNotEmpty)
              Text(
                widget.draft.deliveryNote,
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
          ],
        ],
      ),
      SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AppTextField(
              label: WorkshopStrings.details,
              hint: WorkshopStrings.detailsHint,
              controller: _notes,
              maxLines: null,
              minLines: 2,
              textCapitalization: TextCapitalization.sentences,
            ),
            const SizedBox(height: 6),
            CheckboxListTile(
              value: _offcuts,
              onChanged: (v) => setState(() => _offcuts = v ?? false),
              controlAffinity: ListTileControlAffinity.leading,
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: Text(
                WorkshopStrings.offcuts,
                style: type.label.copyWith(color: palette.textStrong),
              ),
            ),
          ],
        ),
      ),
      Text(
        '${WorkshopStrings.estimatesNote} ${WorkshopStrings.validFor(widget.draft.validHours)}',
        style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
      ),
      const SizedBox(height: AppSpacing.md),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.quoteTitle),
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
                padding: const EdgeInsets.only(bottom: 12),
                child: Entrance(delay: AppMotion.staggered(i), child: s),
              ),
          ],
        ),
      ),
      bottomNavigationBar: BottomActionArea(
        leading: WorkshopStrings.quotedTotal,
        trailing: Formats.money(input.total),
        above: FormBanner(message: formError),
        child: Shake(
          trigger: failedAttempts,
          child: AppButton.primary(
            label: WorkshopStrings.sendQuote,
            loading: submitting,
            onPressed: _send,
          ),
        ),
      ),
    );
  }
}

/// Figma radio row: a cream pill with a round mark.
class _RadioRow extends StatelessWidget {
  const _RadioRow({required this.label, required this.selected, required this.onTap});

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Semantics(
      selected: selected,
      inMutuallyExclusiveGroup: true,
      button: true,
      child: Material(
        color: selected ? palette.selection : palette.background,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(11),
          side: BorderSide(color: palette.line),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(11),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
            child: Row(
              children: [
                SelectionMark(selected: selected, shape: SelectionShape.circle),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    label,
                    style: context.type.label.copyWith(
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
    );
  }
}

/// The draft's material and extra lines with their amounts.
class _Lines extends StatelessWidget {
  const _Lines({required this.materials, required this.extras});

  final List<Json> materials;
  final List<Json> extras;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    Widget line(Json l, {bool buyers = false}) => Padding(
      padding: const EdgeInsets.only(top: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l['description'] as String,
                  style: type.note.copyWith(color: palette.textStrong),
                ),
                if (buyers)
                  Text(
                    WorkshopStrings.buyerSupplied,
                    style: type.micro.copyWith(color: palette.textSubtle),
                  ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Text(
            Formats.money((l['amount'] as num).toInt()),
            style: type.note.copyWith(
              color: buyers ? palette.textSubtle : palette.textStrong,
              decoration: buyers ? TextDecoration.lineThrough : null,
            ),
          ),
        ],
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (materials.isNotEmpty) ...[
          Text(
            WorkshopStrings.materialLines,
            style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
          ),
          for (final m in materials) line(m, buyers: m['source'] == 'customer'),
        ],
        if (extras.isNotEmpty) ...[
          const SizedBox(height: 10),
          Text(
            WorkshopStrings.extras,
            style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
          ),
          for (final e in extras) line(e),
        ],
      ],
    );
  }
}
