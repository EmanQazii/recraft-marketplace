import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../core/widgets/feedback/reason_sheet.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../chat/domain/conversation.dart';
import '../../chat/presentation/open_chat.dart';
import '../../explore/presentation/widgets/detail_parts.dart';
import '../../purchasing/application/orders_providers.dart';
import '../../purchasing/domain/order.dart';
import '../../purchasing/presentation/widgets/order_parts.dart';
import '../application/seller_providers.dart';
import '../data/seller_repository.dart';
import '../domain/seller_order.dart';
import '../seller_strings.dart';
import 'widgets/fee_sheet.dart';

/// Figma "ReCraft · Purchase Request Details · Seller" (204:3106) from `GET /orders/{id}`.
/// Added to the Figma frame: the seller's next step as the backend lists it in `actions`
/// (accept, decline, change the delivery fee, ready, out for delivery, completed, cancel),
/// the money summary and the timeline.
class SellerRequestDetailScreen extends ConsumerStatefulWidget {
  const SellerRequestDetailScreen({super.key, required this.id});

  final int id;

  @override
  ConsumerState<SellerRequestDetailScreen> createState() => _SellerRequestDetailScreenState();
}

class _SellerRequestDetailScreenState extends ConsumerState<SellerRequestDetailScreen> {
  bool _busy = false;

  Future<void> _run(String action, Future<Order> Function(SellerRepository repo) call) async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    try {
      await call(ref.read(sellerRepositoryProvider));
      unawaited(HapticFeedback.mediumImpact());
      messenger.showSnackBar(SnackBar(content: Text(SellerStrings.acted(action))));
      ref
        ..invalidate(orderProvider(widget.id))
        ..refreshRequests();
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _simple(String action) =>
      _run(action, (repo) => repo.actOnRequest(widget.id, action));

  Future<void> _confirmThen(String action, String title, String body, String label) async {
    final ok = await showConfirmSheet(
      context,
      title: title,
      message: body,
      confirmLabel: label,
      cancelLabel: SellerStrings.notNow,
    );
    if (ok && mounted) await _simple(action);
  }

  Future<void> _withReason(
    String action,
    String title,
    String body,
    String label,
    String hint,
  ) async {
    final reason = await showReasonSheet(
      context,
      title: title,
      message: body,
      confirmLabel: label,
      cancelLabel: SellerStrings.keepRequest,
      hint: hint,
      reasonRequired: true,
    );
    if (reason == null || !mounted) return;
    await _run(action, (repo) => repo.actOnRequest(widget.id, action, reason: reason));
  }

  Future<void> _changeFee(Order o) async {
    final result = await showFeeSheet(context, current: o.deliveryFee);
    if (result == null || !mounted) return;
    await _run(
      'revise-fee',
      (repo) => repo.reviseFee(widget.id, fee: result.$1, reason: result.$2),
    );
  }

  @override
  Widget build(BuildContext context) {
    final order = ref.watch(orderProvider(widget.id));
    return switch (order) {
      AsyncData(:final value) => Scaffold(
        appBar: const AppHeaderBar(title: SellerStrings.requestDetails),
        body: RefreshIndicator(
          color: context.palette.primary,
          backgroundColor: context.palette.field,
          onRefresh: () => ref.refresh(orderProvider(widget.id).future),
          child: _Details(order: value),
        ),
        bottomNavigationBar: _actions(value),
      ),
      AsyncError(:final error) => DetailPlaceholder(
        error: error,
        onRetry: () => ref.invalidate(orderProvider(widget.id)),
      ),
      _ => const DetailPlaceholder(),
    };
  }

  Widget _actions(Order o) {
    final contact = AppButton.secondary(
      label: SellerStrings.contactBuyer,
      onPressed: () => openChat(context, ref, ChatContext.order, widget.id),
    );
    final main = switch (o) {
      _ when o.can('confirm') => AppButton.primary(
        label: SellerStrings.accept,
        loading: _busy,
        onPressed: () => _confirmThen(
          'confirm',
          SellerStrings.acceptTitle,
          SellerStrings.acceptBody,
          SellerStrings.accept,
        ),
      ),
      _ when o.can('mark_ready') => AppButton.primary(
        label: SellerStrings.markReady,
        loading: _busy,
        onPressed: () => _simple('ready'),
      ),
      _ when o.can('out_for_delivery') => AppButton.primary(
        label: SellerStrings.outForDelivery,
        loading: _busy,
        onPressed: () => _simple('out-for-delivery'),
      ),
      _ when o.can('complete') => AppButton.primary(
        label: SellerStrings.complete,
        loading: _busy,
        onPressed: () => _confirmThen(
          'complete',
          SellerStrings.completeTitle,
          SellerStrings.completeBody,
          SellerStrings.complete,
        ),
      ),
      _ => null,
    };
    final stop = o.can('reject')
        ? AppButton.secondary(
            label: SellerStrings.decline,
            onPressed: _busy
                ? null
                : () => _withReason(
                    'reject',
                    SellerStrings.declineTitle,
                    SellerStrings.declineBody,
                    SellerStrings.decline,
                    SellerStrings.declineHint,
                  ),
          )
        : o.can('cancel')
        ? AppButton.secondary(
            label: SellerStrings.cancelOrder,
            onPressed: _busy
                ? null
                : () => _withReason(
                    'cancel',
                    SellerStrings.cancelTitle,
                    SellerStrings.cancelBody,
                    SellerStrings.cancelOrder,
                    SellerStrings.cancelHint,
                  ),
          )
        : null;

    return BottomActionArea(
      above: o.can('revise_fee')
          ? TextButton.icon(
              onPressed: _busy ? null : () => _changeFee(o),
              icon: const Icon(Icons.local_shipping_outlined, size: 18),
              label: const Text(SellerStrings.changeFee),
              style: TextButton.styleFrom(foregroundColor: context.palette.accent),
            )
          : null,
      child: main == null
          ? Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                AppButton.primary(
                  label: SellerStrings.contactBuyer,
                  onPressed: () => openChat(context, ref, ChatContext.order, widget.id),
                ),
                if (stop != null) ...[const SizedBox(height: AppSpacing.xs), stop],
              ],
            )
          : Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                main,
                const SizedBox(height: AppSpacing.xs),
                Row(
                  children: [
                    Expanded(child: contact),
                    if (stop != null) ...[
                      const SizedBox(width: AppSpacing.xs),
                      Expanded(child: stop),
                    ],
                  ],
                ),
              ],
            ),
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
      Align(
        alignment: Alignment.centerLeft,
        child: OrderStatusPill(status: o.status, label: o.status.sellerLabel),
      ),
      const SizedBox(height: 8),
      Text(o.status.sellerExplanation, style: type.body.copyWith(color: palette.textSubtle)),
      if (o.cancelReason != null)
        Text(o.cancelReason!, style: type.note.copyWith(color: palette.textStrong)),
      if (o.expiresAt != null && o.status.isOpen)
        Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(
            'Respond by ${Formats.dateTime(o.expiresAt!)}',
            style: type.micro.copyWith(color: palette.warm),
          ),
        ),
      const SizedBox(height: 12),
      _Card(
        title: SellerStrings.buyerInfo,
        children: [
          Text(o.contactName, style: type.body.copyWith(color: palette.textStrong)),
          const SizedBox(height: 4),
          Text(Formats.date(o.createdAt), style: type.note.copyWith(color: palette.textSubtle)),
          if (o.contactPhone != null)
            _Line(label: SellerStrings.phone, value: o.contactPhone!)
          else if (o.contactNote != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(o.contactNote!, style: type.micro.copyWith(color: palette.textSubtle)),
            ),
          if (o.shipToAddress != null) _Line(label: SellerStrings.shipTo, value: o.shipToAddress!),
          if (o.buyerNote != null) _Line(label: SellerStrings.buyerNote, value: o.buyerNote!),
        ],
      ),
      const SizedBox(height: 14),
      _Card(
        title: SellerStrings.requestedItems,
        children: [
          Text(
            SellerStrings.itemsCount(o.items.length),
            style: type.label.copyWith(fontWeight: FontWeight.w600, color: palette.primary),
          ),
          const SizedBox(height: 6),
          for (final item in o.items)
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Text(
                      '${item.title}  × ${item.quantity}',
                      style: type.body.copyWith(color: palette.textStrong),
                    ),
                  ),
                  Text(
                    Formats.money(item.lineTotal),
                    style: type.note.copyWith(color: palette.textStrong),
                  ),
                ],
              ),
            ),
          Divider(height: 18, color: palette.line),
          _Line(label: SellerStrings.itemsTotal, value: Formats.money(o.itemsTotal)),
          _Line(
            label: SellerStrings.deliveryFee,
            value: o.deliveryFee == 0 ? SellerStrings.free : Formats.money(o.deliveryFee),
          ),
          _Line(label: SellerStrings.total, value: Formats.money(o.total), strong: true),
        ],
      ),
      const SizedBox(height: 14),
      _Card(
        title: SellerStrings.receiving,
        children: [
          Text(
            o.deliveryMethod.label,
            style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
          ),
          const SizedBox(height: 4),
          Text(SellerStrings.receivingNote, style: type.note.copyWith(color: palette.textSubtle)),
        ],
      ),
      if (o.history.isNotEmpty) ...[
        const SizedBox(height: 18),
        Text(
          SellerStrings.timeline,
          style: type.headline.copyWith(fontSize: 20, color: palette.textStrong),
        ),
        const SizedBox(height: 8),
        OrderTimeline(events: o.history),
      ],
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
          i < 12 ? Entrance(delay: AppMotion.staggered(i ~/ 2), child: s) : s,
      ],
    );
  }
}

/// A Figma detail card: a 20 px heading over its lines.
class _Card extends StatelessWidget {
  const _Card({required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => SurfaceCard(
    radius: 16,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: context.type.headline.copyWith(fontSize: 20, color: context.palette.textStrong),
        ),
        const SizedBox(height: 8),
        ...children,
      ],
    ),
  );
}

class _Line extends StatelessWidget {
  const _Line({required this.label, required this.value, this.strong = false});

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
      padding: const EdgeInsets.only(top: 4),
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
