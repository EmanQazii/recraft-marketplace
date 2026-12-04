import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/coming_soon.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../explore/explore_strings.dart';
import '../application/orders_providers.dart';
import '../data/orders_repository.dart';
import '../domain/order.dart';
import '../purchasing_strings.dart';
import 'widgets/order_parts.dart';

/// Figma "ReCraft · Purchase Request Details" (171:1605) from `GET /orders/{id}`, with a
/// timeline of the order's history and the buyer's actions the backend allows now
/// (cancel, accept or decline a revised fee). Pull to refresh.
class OrderDetailScreen extends ConsumerWidget {
  const OrderDetailScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final order = ref.watch(orderProvider(id));
    return Scaffold(
      appBar: const AppHeaderBar(title: PurchasingStrings.requestDetails),
      body: switch (order) {
        AsyncData(:final value) => RefreshIndicator(
          color: context.palette.primary,
          onRefresh: () => ref.refresh(orderProvider(id).future),
          child: _Details(order: value),
        ),
        AsyncError(:final error) => Center(
          child: EmptyState(
            icon: Icons.cloud_off_outlined,
            title: ExploreStrings.loadFailed,
            message: error is ApiException ? error.message : '',
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: () => ref.invalidate(orderProvider(id)),
            ),
          ),
        ),
        _ => const Padding(
          padding: EdgeInsets.all(AppSpacing.pageGutter),
          child: Column(
            children: [
              Skeleton(height: 70, radius: 15),
              SizedBox(height: AppSpacing.md),
              Skeleton(height: 120, radius: 15),
              SizedBox(height: AppSpacing.md),
              Skeleton(height: 90, radius: 15),
            ],
          ),
        ),
      },
      bottomNavigationBar: order.value == null ? null : _Actions(order: order.value!),
    );
  }
}

class _Details extends StatelessWidget {
  const _Details({required this.order});

  final Order order;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final o = order;
    final sections = <Widget>[
      const SizedBox(height: AppSpacing.md),
      SurfaceCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            OrderStatusPill(status: o.status),
            const SizedBox(height: AppSpacing.xs),
            Text(o.status.explanation, style: type.note.copyWith(color: palette.textSubtle)),
            if (o.cancelReason != null)
              Text(o.cancelReason!, style: type.note.copyWith(color: palette.textStrong)),
            if (o.expiresAt != null && o.status.isOpen)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  PurchasingStrings.expires(o.expiresAt!),
                  style: type.micro.copyWith(color: palette.warm),
                ),
              ),
          ],
        ),
      ),
      const SizedBox(height: AppSpacing.md),
      _Pairs(
        pairs: [
          (PurchasingStrings.requestId, o.reference),
          (PurchasingStrings.submitted, Formats.date(o.createdAt)),
        ],
      ),
      const PurchasingHeading(PurchasingStrings.requested),
      for (final item in o.items)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: SurfaceCard(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        item.title,
                        style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                      ),
                      Text(o.providerName, style: type.micro.copyWith(color: palette.textSubtle)),
                    ],
                  ),
                ),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      Formats.money(item.lineTotal),
                      style: type.label.copyWith(color: palette.primary),
                    ),
                    Text(
                      'Qty ${item.quantity}',
                      style: type.micro.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      const PurchasingHeading(PurchasingStrings.summary),
      SummaryCard(
        rows: [
          ('Items total', Formats.money(o.itemsTotal)),
          (
            PurchasingStrings.deliveryFeeLabel,
            o.deliveryFee == 0 ? PurchasingStrings.free : Formats.money(o.deliveryFee),
          ),
        ],
        total: (PurchasingStrings.estimatedTotal, Formats.money(o.total)),
      ),
      PurchasingHeading(
        o.providerKind == 'craftsman' ? PurchasingStrings.makerInfo : PurchasingStrings.sellerInfo,
      ),
      SurfaceCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AppIcon(AppAssets.iconStore, size: 20, color: palette.textStrong),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        o.providerName,
                        style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                      ),
                      Text(
                        [?o.providerCity, o.deliveryMethod.label].join(' · '),
                        style: type.micro.copyWith(color: palette.textSubtle),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            Divider(height: 20, color: palette.line),
            _Pairs(
              pairs: [
                (PurchasingStrings.receivingLabel, o.deliveryMethod.label),
                if (o.shipToAddress != null) (PurchasingStrings.shipTo, o.shipToAddress!),
                (PurchasingStrings.phone, o.contactPhone ?? '—'),
                if (o.buyerNote != null) (PurchasingStrings.yourNote, o.buyerNote!),
              ],
            ),
            if (o.contactNote != null && o.contactPhone == null) ...[
              const SizedBox(height: 6),
              Text(o.contactNote!, style: type.micro.copyWith(color: palette.textSubtle)),
            ],
          ],
        ),
      ),
      if (o.history.isNotEmpty) ...[
        const PurchasingHeading(PurchasingStrings.timeline),
        OrderTimeline(events: o.history),
      ],
      const SizedBox(height: AppSpacing.lg),
    ];
    return ListView(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
      children: [
        for (final (i, s) in sections.indexed)
          i < 12 ? Entrance(delay: AppMotion.staggered(i ~/ 2), child: s) : s,
      ],
    );
  }
}

class _Pairs extends StatelessWidget {
  const _Pairs({required this.pairs});

  final List<(String, String)> pairs;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      children: [
        for (final (label, value) in pairs)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 2),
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
          ),
      ],
    );
  }
}

/// Contact plus whatever the backend lists in `actions` for the buyer.
class _Actions extends ConsumerStatefulWidget {
  const _Actions({required this.order});

  final Order order;

  @override
  ConsumerState<_Actions> createState() => _ActionsState();
}

class _ActionsState extends ConsumerState<_Actions> {
  bool _busy = false;

  Future<void> _run(String action, {String? reason}) async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    try {
      await ref.read(ordersRepositoryProvider).act(widget.order.id, action, reason: reason);
      ref
        ..invalidate(orderProvider(widget.order.id))
        ..invalidate(myOrdersProvider);
      if (action != 'accept-fee') {
        messenger.showSnackBar(const SnackBar(content: Text(PurchasingStrings.cancelled)));
      }
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _cancel() async {
    final needsReason = widget.order.status != OrderStatus.placed;
    final reason = await showModalBottomSheet<String>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      builder: (context) => _CancelSheet(needsReason: needsReason),
    );
    if (reason != null) await _run('cancel', reason: reason.isEmpty ? null : reason);
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final o = widget.order;
    final buttons = <Widget>[
      if (o.can('accept_fee')) ...[
        AppButton.primary(
          label: PurchasingStrings.acceptFee,
          loading: _busy,
          onPressed: () => _run('accept-fee'),
        ),
        const SizedBox(height: AppSpacing.xs),
        AppButton.secondary(
          label: PurchasingStrings.declineFee,
          onPressed: _busy ? null : () => _run('decline-fee'),
        ),
      ] else ...[
        AppButton.primary(
          label: PurchasingStrings.contactSeller,
          onPressed: () => showComingSoon(context, ExploreStrings.chat),
        ),
        if (o.can('cancel')) ...[
          const SizedBox(height: AppSpacing.xs),
          AppButton.secondary(
            label: PurchasingStrings.cancelRequest,
            loading: _busy,
            onPressed: _cancel,
          ),
        ],
      ],
    ];
    return DecoratedBox(
      decoration: BoxDecoration(
        color: palette.background,
        border: Border(top: BorderSide(color: palette.line)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.screenGutter,
            10,
            AppSpacing.screenGutter,
            10,
          ),
          child: Column(mainAxisSize: MainAxisSize.min, children: buttons),
        ),
      ),
    );
  }
}

/// Confirms a cancel; completes with the reason ('' when none was needed), or null.
class _CancelSheet extends StatefulWidget {
  const _CancelSheet({required this.needsReason});

  final bool needsReason;

  @override
  State<_CancelSheet> createState() => _CancelSheetState();
}

class _CancelSheetState extends State<_CancelSheet> {
  final _reason = TextEditingController();

  @override
  void dispose() {
    _reason.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                PurchasingStrings.cancelTitle,
                style: type.headline.copyWith(fontSize: 24, color: palette.textStrong),
              ),
              const SizedBox(height: 10),
              Text(
                PurchasingStrings.cancelBody,
                style: type.bodySmall.copyWith(color: palette.textSubtle),
              ),
              const SizedBox(height: AppSpacing.md),
              TextField(
                controller: _reason,
                onChanged: (_) => setState(() {}),
                maxLines: 2,
                decoration: const InputDecoration(hintText: PurchasingStrings.cancelReasonHint),
              ),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(
                label: PurchasingStrings.cancelRequest,
                onPressed: widget.needsReason && _reason.text.trim().isEmpty
                    ? null
                    : () => Navigator.pop(context, _reason.text.trim()),
              ),
              const SizedBox(height: 10),
              AppButton.secondary(
                label: PurchasingStrings.keepRequest,
                onPressed: () => Navigator.pop(context),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
