import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../application/plan_providers.dart';
import '../data/plan_repository.dart';
import '../domain/quote_request.dart';
import '../plan_strings.dart';
import 'widgets/project_cards.dart';
import 'widgets/quote_parts.dart';

/// Figma "ReCraft · Quote Comparison" (174:1749), from `GET /requests/{id}`: each invited
/// craftsman's answer side by side. Choosing a quote is `POST /quotes/{id}/accept`, which
/// starts the job and closes the other invitations. An open request can also be cancelled.
class QuoteComparisonScreen extends ConsumerStatefulWidget {
  const QuoteComparisonScreen({super.key, required this.id});

  final int id;

  @override
  ConsumerState<QuoteComparisonScreen> createState() => _QuoteComparisonScreenState();
}

class _QuoteComparisonScreenState extends ConsumerState<QuoteComparisonScreen> {
  bool _busy = false;

  Future<void> _run(Future<QuoteRequest> Function(PlanRepository repo) action) async {
    setState(() => _busy = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      await action(ref.read(planRepositoryProvider));
      ref
        ..invalidate(quoteRequestProvider(widget.id))
        ..invalidate(myPlansProvider);
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
      rethrow;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _choose(Invitation invitation) async {
    final quote = invitation.quote!;
    final ok = await showConfirmSheet(
      context,
      title: PlanStrings.confirmTitle,
      message: PlanStrings.confirmBody(invitation.craftsman.name, quote.total),
      confirmLabel: PlanStrings.chooseQuote,
      cancelLabel: PlanStrings.confirmCancel,
    );
    if (!ok || !mounted) return;
    try {
      await _run((repo) => repo.acceptQuote(quote.id));
    } on ApiException {
      return;
    }
    unawaited(HapticFeedback.mediumImpact());
    if (!mounted) return;
    await showMessageSheet(
      context,
      icon: Icons.handshake_outlined,
      title: PlanStrings.acceptedTitle,
      message: PlanStrings.acceptedBody,
      actionLabel: PlanStrings.acceptedAction,
    );
  }

  Future<void> _cancel() async {
    final ok = await showConfirmSheet(
      context,
      title: PlanStrings.cancelTitle,
      message: PlanStrings.cancelBody,
      confirmLabel: PlanStrings.cancelRequest,
      cancelLabel: PlanStrings.keepRequest,
    );
    if (!ok || !mounted) return;
    try {
      await _run((repo) => repo.cancelRequest(widget.id));
    } on ApiException {
      return;
    }
  }

  @override
  Widget build(BuildContext context) {
    final request = ref.watch(quoteRequestProvider(widget.id));
    return switch (request) {
      AsyncData(:final value) => _loaded(value),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(quoteRequestProvider(widget.id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }

  Widget _loaded(QuoteRequest r) {
    final palette = context.palette;
    final type = context.type;
    final awaiting = r.invitations.any((i) => i.status == 'requested');
    final canCancel = r.actions.contains('cancel');
    final (tone, icon) = switch (r.status) {
      'open' => (StatusTone.waiting, Icons.schedule_rounded),
      'accepted' => (StatusTone.positive, Icons.handshake_outlined),
      _ => (StatusTone.neutral, Icons.block_outlined),
    };
    final sections = <Widget>[
      ProjectSummaryCard(
        title: r.title,
        params: r.plan?.params ?? const {},
        quantity: r.plan?.quantity ?? 1,
      ),
      const SizedBox(height: AppSpacing.sm),
      Align(
        alignment: Alignment.centerLeft,
        child: StatusBadge(label: PlanStrings.requestStatus(r.status), tone: tone, icon: icon),
      ),
      if (r.isPublic) ...[
        const SizedBox(height: AppSpacing.xs),
        Row(
          children: [
            Icon(Icons.campaign_outlined, size: 16, color: palette.primary),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                PlanStrings.publicJobStatus(r.quoteCount, r.openUntil, r.acceptingQuotes),
                style: type.note.copyWith(fontWeight: FontWeight.w600, color: palette.primary),
              ),
            ),
          ],
        ),
      ],
      const PlanHeading(PlanStrings.responses),
      if (r.isPublic && r.invitations.isEmpty && r.isOpen)
        const Padding(
          padding: EdgeInsets.only(bottom: 10),
          child: EmptyState(
            icon: Icons.hourglass_top_rounded,
            title: PlanStrings.waitingTitle,
            message: PlanStrings.waitingBody,
          ),
        ),
      for (final i in r.invitations)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: InvitationCard(
            invitation: i,
            onDetails: () => showQuoteDetails(context, i),
            onChoose: r.isOpen && i.canAccept && !_busy ? () => _choose(i) : null,
          ),
        ),
      if (r.isOpen && awaiting)
        Text(
          PlanStrings.chooseAnyTime,
          style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle),
        ),
      const SizedBox(height: AppSpacing.sm),
      Text(AppStrings.phonePrivate, style: type.micro.copyWith(color: palette.textSubtle)),
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: PlanStrings.quotesTitle),
      body: RefreshIndicator(
        color: palette.primary,
        backgroundColor: palette.field,
        onRefresh: () async {
          ref.invalidate(quoteRequestProvider(widget.id));
          await ref.read(quoteRequestProvider(widget.id).future);
        },
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.pageGutter,
            AppSpacing.md,
            AppSpacing.pageGutter,
            0,
          ),
          children: [
            for (final (i, s) in sections.indexed)
              i < 8 ? Entrance(delay: AppMotion.staggered(i), child: s) : s,
          ],
        ),
      ),
      bottomNavigationBar: canCancel
          ? BottomActionArea(
              child: AppButton.secondary(
                label: PlanStrings.cancelRequest,
                loading: _busy,
                onPressed: _cancel,
              ),
            )
          : null,
    );
  }
}
