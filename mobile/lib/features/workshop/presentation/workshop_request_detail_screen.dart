import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/reason_sheet.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/media/net_image.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../chat/domain/conversation.dart';
import '../../chat/presentation/open_chat.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../../plan/domain/quote_request.dart';
import '../application/workshop_providers.dart';
import '../data/workshop_repository.dart';
import '../domain/workshop_request.dart';
import '../workshop_strings.dart';

/// Figma "ReCraft · Project Request Details · Craftsman" (204:3110) from `GET /requests/{id}`:
/// the project and its photos, the buyer, what they want, material availability, and the
/// invitation's actions (quote, decline). Once the buyer chooses the quote, it opens the job.
class WorkshopRequestDetailScreen extends ConsumerStatefulWidget {
  const WorkshopRequestDetailScreen({super.key, required this.id});

  final int id;

  @override
  ConsumerState<WorkshopRequestDetailScreen> createState() => _State();
}

class _State extends ConsumerState<WorkshopRequestDetailScreen> {
  bool _busy = false;

  Future<void> _decline() async {
    final reason = await showReasonSheet(
      context,
      title: WorkshopStrings.declineTitle,
      message: WorkshopStrings.declineBody,
      confirmLabel: WorkshopStrings.decline,
      cancelLabel: WorkshopStrings.keepRequest,
      hint: WorkshopStrings.declineHint,
    );
    if (reason == null || !mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    try {
      await ref
          .read(workshopRepositoryProvider)
          .decline(widget.id, reason: reason.isEmpty ? null : reason);
      messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.declined)));
      ref.refreshRequests();
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// "Not interested" on a public job: it leaves the job board.
  Future<void> _hide() async {
    final messenger = ScaffoldMessenger.of(context);
    final router = GoRouter.of(context);
    setState(() => _busy = true);
    try {
      await ref.read(workshopRepositoryProvider).hideJob(widget.id);
      messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.hidden)));
      ref.refreshRequests();
      if (router.canPop()) router.pop();
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final request = ref.watch(workshopRequestProvider(widget.id));
    return switch (request) {
      AsyncData(:final value) => Scaffold(
        appBar: const AppHeaderBar(title: WorkshopStrings.requestDetails),
        body: RefreshIndicator(
          color: context.palette.primary,
          backgroundColor: context.palette.field,
          onRefresh: () => ref.refresh(workshopRequestProvider(widget.id).future),
          child: _Details(request: value),
        ),
        bottomNavigationBar: _actions(value),
      ),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(workshopRequestProvider(widget.id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }

  Widget? _actions(QuoteRequest r) {
    final invitation = r.myInvitation;
    if (invitation == null && r.actions.contains('quote')) {
      // A public job this craftsman has not quoted yet.
      return BottomActionArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AppButton.primary(
              label: WorkshopStrings.submitQuote,
              onPressed: _busy ? null : () => context.push(AppRoutes.quoteForm(r.id)),
            ),
            const SizedBox(height: AppSpacing.xs),
            AppButton.secondary(
              label: WorkshopStrings.notInterested,
              loading: _busy,
              onPressed: _hide,
            ),
          ],
        ),
      );
    }
    final canQuote = invitation?.actions.contains('quote') ?? false;
    final canDecline = invitation?.actions.contains('decline') ?? false;
    final chat = AppButton.secondary(
      label: WorkshopStrings.openChat,
      onPressed: () => openChat(context, ref, ChatContext.request, widget.id),
    );
    if (r.jobId != null && invitation?.status == 'accepted') {
      return BottomActionArea(
        child: AppButton.primary(
          label: WorkshopStrings.viewJob,
          onPressed: () => context.push(AppRoutes.workshopJob(r.jobId!)),
        ),
      );
    }
    if (!canQuote && !canDecline) return BottomActionArea(child: chat);
    return BottomActionArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (canQuote)
            AppButton.primary(
              label: invitation?.quote == null
                  ? WorkshopStrings.submitQuote
                  : WorkshopStrings.updateQuote,
              onPressed: _busy ? null : () => context.push(AppRoutes.quoteForm(r.id)),
            ),
          const SizedBox(height: AppSpacing.xs),
          Row(
            children: [
              Expanded(child: chat),
              if (canDecline) ...[
                const SizedBox(width: AppSpacing.xs),
                Expanded(
                  child: AppButton.secondary(
                    label: WorkshopStrings.decline,
                    loading: _busy,
                    onPressed: _decline,
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

class _Details extends StatelessWidget {
  const _Details({required this.request});

  final QuoteRequest request;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final r = request;
    final invitation = r.myInvitation;
    final quote = invitation?.quote;
    final sections = <Widget>[
      Align(
        alignment: Alignment.centerLeft,
        child: StatusBadge(
          label: r.invitationLabel,
          tone: const {'New', 'Public job'}.contains(r.invitationLabel)
              ? StatusTone.waiting
              : StatusTone.neutral,
          icon: r.isPublic && invitation == null ? Icons.campaign_outlined : Icons.schedule_rounded,
        ),
      ),
      if (r.isPublic && invitation == null)
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text(
            WorkshopStrings.publicJobNote,
            style: type.micro.copyWith(color: palette.textSubtle),
          ),
        ),
      if (invitation?.status == 'requested' && invitation?.expiresAt != null)
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text(
            WorkshopStrings.respondBy(invitation!.expiresAt!),
            style: type.micro.copyWith(color: palette.warm),
          ),
        ),
      const SizedBox(height: 12),
      SurfaceCard(
        radius: 16,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (r.photos.isNotEmpty) ...[
              SizedBox(
                height: 150,
                child: ListView.separated(
                  scrollDirection: Axis.horizontal,
                  itemCount: r.photos.length,
                  separatorBuilder: (_, _) => const SizedBox(width: 8),
                  itemBuilder: (context, i) => AspectRatio(
                    aspectRatio: r.photos.length == 1 ? 2.1 : 1.3,
                    child: NetImage(url: r.photos[i].url, radius: 12),
                  ),
                ),
              ),
              const SizedBox(height: 10),
            ],
            Text(r.title, style: type.headline.copyWith(fontSize: 22, color: palette.textStrong)),
            if (r.sizesLine != null)
              Text(
                r.sizesLine!,
                style: type.label.copyWith(fontWeight: FontWeight.w600, color: palette.textSubtle),
              ),
          ],
        ),
      ),
      _Card(
        title: WorkshopStrings.buyerInfo,
        children: [
          Text(r.customerName, style: type.label.copyWith(color: palette.textStrong)),
          const SizedBox(height: 4),
          Text(
            Formats.shortDate(r.createdAt),
            style: type.note.copyWith(color: palette.textSubtle),
          ),
          if (r.deliveryAddress != null) _Pair(WorkshopStrings.deliverTo, r.deliveryAddress!),
        ],
      ),
      _Card(
        title: WorkshopStrings.buyerWants,
        children: [
          if (r.description != null)
            Text(r.description!, style: type.bodySmall.copyWith(color: palette.textStrong)),
          _Pair(WorkshopStrings.materials, r.materialsLine),
          if (r.budget != null) _Pair(WorkshopStrings.budget, Formats.money(r.budget!)),
        ],
      ),
      if (r.availability != null)
        _Card(
          title: WorkshopStrings.availability,
          children: [Text(r.availability!, style: type.note.copyWith(color: palette.textSubtle))],
        ),
      if (quote != null)
        _Card(
          title: WorkshopStrings.yourQuote,
          children: [
            Text(
              WorkshopStrings.quoteLine(quote.total, quote.timelineDays),
              style: type.label.copyWith(fontSize: 16, color: palette.primary),
            ),
            Text(quote.materialSummary, style: type.micro.copyWith(color: palette.textSubtle)),
          ],
        ),
      const _Card(
        title: WorkshopStrings.nextSteps,
        children: [_Note(WorkshopStrings.nextStepsBody)],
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
          Text(
            title,
            style: context.type.headline.copyWith(fontSize: 19, color: context.palette.textStrong),
          ),
          const SizedBox(height: 6),
          ...children,
        ],
      ),
    ),
  );
}

class _Note extends StatelessWidget {
  const _Note(this.text);

  final String text;

  @override
  Widget build(BuildContext context) =>
      Text(text, style: context.type.note.copyWith(color: context.palette.textSubtle));
}

class _Pair extends StatelessWidget {
  const _Pair(this.label, this.value);

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Padding(
      padding: const EdgeInsets.only(top: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: type.note.copyWith(color: palette.textSubtle)),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Text(
              value,
              textAlign: TextAlign.right,
              style: type.note.copyWith(color: palette.textStrong),
            ),
          ),
        ],
      ),
    );
  }
}
