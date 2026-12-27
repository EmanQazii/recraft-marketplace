import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../core/widgets/feedback/reason_sheet.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../chat/domain/conversation.dart';
import '../../chat/presentation/open_chat.dart';
import '../../explore/explore_strings.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../application/workshop_providers.dart';
import '../data/workshop_repository.dart';
import '../domain/job.dart';
import '../workshop_strings.dart';
import 'widgets/payment_sheet.dart';

/// The craftsman's job, from `GET /jobs/{id}` (no Figma frame; "View Job" on Active Jobs):
/// the agreed amounts, what is paid, the schedule, the buyer's phone and the timeline, with
/// the next step the backend allows (ready, complete, record a payment, cancel).
class JobDetailScreen extends ConsumerStatefulWidget {
  const JobDetailScreen({super.key, required this.id});

  final int id;

  @override
  ConsumerState<JobDetailScreen> createState() => _JobDetailScreenState();
}

class _JobDetailScreenState extends ConsumerState<JobDetailScreen> {
  bool _busy = false;

  Future<void> _run(String done, Future<Job> Function(WorkshopRepository repo) call) async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    try {
      await call(ref.read(workshopRepositoryProvider));
      unawaited(HapticFeedback.mediumImpact());
      messenger.showSnackBar(SnackBar(content: Text(WorkshopStrings.acted(done))));
      ref.refreshJobs();
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _confirmed(String action, String title, String body, String label) async {
    final ok = await showConfirmSheet(
      context,
      title: title,
      message: body,
      confirmLabel: label,
      cancelLabel: WorkshopStrings.notYet,
    );
    if (ok && mounted) await _run(action, (repo) => repo.actOnJob(widget.id, action));
  }

  Future<void> _payment() async {
    final entry = await showPaymentSheet(context);
    if (entry == null || !mounted) return;
    await _run(
      'payment',
      (repo) =>
          repo.recordPayment(widget.id, kind: entry.kind, amount: entry.amount, note: entry.note),
    );
  }

  Future<void> _cancel() async {
    final reason = await showReasonSheet(
      context,
      title: WorkshopStrings.cancelTitle,
      message: WorkshopStrings.cancelBody,
      confirmLabel: WorkshopStrings.cancelJob,
      cancelLabel: WorkshopStrings.keepJob,
      hint: WorkshopStrings.cancelHint,
      reasonRequired: true,
    );
    if (reason == null || !mounted) return;
    await _run('cancel', (repo) => repo.actOnJob(widget.id, 'cancel', body: {'reason': reason}));
  }

  @override
  Widget build(BuildContext context) {
    final job = ref.watch(workshopJobProvider(widget.id));
    return switch (job) {
      AsyncData(:final value) => Scaffold(
        appBar: const AppHeaderBar(title: WorkshopStrings.jobDetails),
        body: RefreshIndicator(
          color: context.palette.primary,
          backgroundColor: context.palette.field,
          onRefresh: () => ref.refresh(workshopJobProvider(widget.id).future),
          child: _Details(job: value),
        ),
        bottomNavigationBar: _actions(value),
      ),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(workshopJobProvider(widget.id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }

  Widget _actions(Job j) {
    final main = j.can('ready')
        ? AppButton.primary(
            label: WorkshopStrings.markReady,
            loading: _busy,
            onPressed: () => _confirmed(
              'ready',
              WorkshopStrings.markReadyTitle,
              WorkshopStrings.markReadyBody,
              WorkshopStrings.markReady,
            ),
          )
        : j.can('complete')
        ? AppButton.primary(
            label: WorkshopStrings.complete,
            loading: _busy,
            onPressed: () => _confirmed(
              'complete',
              WorkshopStrings.completeTitle,
              WorkshopStrings.completeBody(j.owed),
              WorkshopStrings.complete,
            ),
          )
        : AppButton.primary(
            label: ExploreStrings.chat,
            onPressed: () => openChat(context, ref, ChatContext.job, widget.id),
          );
    final secondary = [
      if (j.can('record_payment'))
        AppButton.secondary(
          label: WorkshopStrings.recordPayment,
          onPressed: _busy ? null : _payment,
        ),
      if (j.can('cancel'))
        AppButton.secondary(label: WorkshopStrings.cancelJob, onPressed: _busy ? null : _cancel),
    ];
    return BottomActionArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          main,
          if (secondary.isNotEmpty) ...[
            const SizedBox(height: AppSpacing.xs),
            Row(
              children: [
                for (final (i, b) in secondary.indexed) ...[
                  if (i > 0) const SizedBox(width: AppSpacing.xs),
                  Expanded(child: b),
                ],
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _Details extends StatelessWidget {
  const _Details({required this.job});

  final Job job;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final j = job;
    final sections = <Widget>[
      Align(
        alignment: Alignment.centerLeft,
        child: StatusBadge(label: j.status.label, tone: j.status.tone, icon: j.status.icon),
      ),
      const SizedBox(height: 8),
      Text(j.title, style: type.title.copyWith(color: palette.textStrong)),
      Text(j.status.explanation, style: type.body.copyWith(color: palette.textSubtle)),
      _Card(
        title: WorkshopStrings.buyerInfo,
        children: [
          Text(j.customerName, style: type.label.copyWith(color: palette.textStrong)),
          Padding(
            padding: const EdgeInsets.only(top: 4, bottom: 4),
            child: Text(
              AppStrings.phonePrivate,
              style: type.micro.copyWith(color: palette.textSubtle),
            ),
          ),
          _Pair(
            WorkshopStrings.handover,
            j.delivers ? WorkshopStrings.delivers : WorkshopStrings.collects,
          ),
        ],
      ),
      _Card(
        title: WorkshopStrings.agreed,
        children: [
          _Pair(WorkshopStrings.labour, Formats.money(j.labourFee)),
          _Pair(WorkshopStrings.materialEstimate, Formats.money(j.materialEstimate)),
          if (j.deliveryFee > 0) _Pair(WorkshopStrings.delivery, Formats.money(j.deliveryFee)),
          Divider(height: 18, color: palette.line),
          _Pair(WorkshopStrings.total, Formats.money(j.agreedTotal), strong: true),
          _Pair(WorkshopStrings.paid, Formats.money(j.paidTotal)),
          if (j.owed > 0 && j.status != JobStatus.cancelled)
            _Pair(WorkshopStrings.owed, Formats.money(j.owed)),
        ],
      ),
      _Card(
        title: WorkshopStrings.schedule,
        children: [
          Text(
            WorkshopStrings.days(j.timelineDays),
            style: type.note.copyWith(color: palette.textStrong),
          ),
          if (j.agreedDate != null)
            Text(
              WorkshopStrings.dueBy(j.agreedDate!),
              style: type.note.copyWith(fontWeight: FontWeight.w600, color: palette.primary),
            ),
        ],
      ),
      if (j.payments.isNotEmpty)
        _Card(
          title: WorkshopStrings.payments,
          children: [
            for (final p in j.payments)
              _Pair(
                '${p.kind[0].toUpperCase()}${p.kind.substring(1)} · ${Formats.shortDate(p.at)}',
                Formats.money(p.amount),
              ),
          ],
        ),
      if (j.history.isNotEmpty)
        _Card(
          title: WorkshopStrings.timelineTitle,
          children: [
            for (final e in j.history.reversed)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(e.status.icon, size: 16, color: palette.primary),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        [e.status.label, ?e.note].join(' · '),
                        style: type.note.copyWith(color: palette.textStrong),
                      ),
                    ),
                    Text(
                      Formats.dateTime(e.at),
                      style: type.micro.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
          ],
        ),
      const SizedBox(height: AppSpacing.lg),
    ];
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        AppSpacing.md,
        AppSpacing.pageGutter,
        0,
      ),
      children: [
        for (final (i, s) in sections.indexed)
          Entrance(delay: AppMotion.staggered(i.clamp(0, 8)), child: s),
      ],
    );
  }
}

class _Card extends StatelessWidget {
  const _Card({required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 14),
    child: SurfaceCard(
      radius: 16,
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: context.type.headline.copyWith(color: context.palette.textStrong)),
          const SizedBox(height: 6),
          ...children,
        ],
      ),
    ),
  );
}

class _Pair extends StatelessWidget {
  const _Pair(this.label, this.value, {this.strong = false});

  final String label;
  final String value;
  final bool strong;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final style = strong
        ? type.label.copyWith(fontSize: 16, fontWeight: FontWeight.w700, color: palette.primary)
        : type.note.copyWith(color: palette.textStrong);
    return Padding(
      padding: const EdgeInsets.only(top: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: strong ? style : type.note.copyWith(color: palette.textSubtle)),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Text(value, textAlign: TextAlign.right, style: style),
          ),
        ],
      ),
    );
  }
}
