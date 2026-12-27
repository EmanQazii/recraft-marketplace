import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/forms/form_submitter.dart';
import '../../../core/forms/validators.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/media/net_image.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../auth/application/session_controller.dart';
import '../application/cart_controller.dart';
import '../application/orders_providers.dart';
import '../domain/cart_item.dart';
import '../domain/order.dart';
import '../purchasing_strings.dart';
import 'widgets/delivery_location_card.dart';
import 'widgets/order_parts.dart';
import 'widgets/receiving_option.dart';

/// Figma "ReCraft · Purchase Request" (171:1579), adapted to the backend:
/// * buyer details come from the account (orders carry no name or phone of their own);
/// * receiving options and fees come from `/delivery/estimate` for every item; delivery is
///   offered when all items support it, with an address field;
/// * the delivery location (phone position or a city) is saved to the account, so the fees
///   can be worked out and the next request already has it;
/// * each item is sent as its own order (`POST /orders`), as the backend has no cart.
class PurchaseRequestScreen extends ConsumerStatefulWidget {
  const PurchaseRequestScreen({super.key});

  @override
  ConsumerState<PurchaseRequestScreen> createState() => _PurchaseRequestScreenState();
}

/// Availability and total fee of one method across all selected items.
typedef _MethodSummary = ({bool available, int? fee, String? reason});

class _PurchaseRequestScreenState extends ConsumerState<PurchaseRequestScreen> with FormSubmitter {
  DeliveryMethod _method = DeliveryMethod.pickup;
  final _address = TextEditingController();
  final _note = TextEditingController();

  @override
  void dispose() {
    _address.dispose();
    _note.dispose();
    super.dispose();
  }

  _MethodSummary _summarise(DeliveryMethod method, Map<String, List<DeliveryOption>>? options) {
    if (options == null) {
      return (available: method == DeliveryMethod.pickup, fee: null, reason: null);
    }
    var fee = 0;
    for (final itemOptions in options.values) {
      final option = itemOptions.where((o) => o.method == method).firstOrNull;
      if (option == null || !option.available) {
        return (available: false, fee: null, reason: option?.reason);
      }
      fee += option.fee ?? 0;
    }
    return (available: true, fee: fee, reason: null);
  }

  Future<void> _submit() => submitForm(() async {
    final text = _note.text.trim();
    final results = await ref
        .read(checkoutProvider)
        .submit(
          method: _method,
          address: _method == DeliveryMethod.pickup ? null : _address.text.trim(),
          note: text.isEmpty ? null : text,
        );
    if (mounted) context.pushReplacement(AppRoutes.requestSubmitted, extra: results);
  });

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final items = ref.watch(cartProvider);
    final user = ref.watch(sessionProvider).value;
    final options = ref.watch(deliveryOptionsProvider);
    final total = items.fold<int>(0, (sum, i) => sum + i.subtotal);

    String? feeNote(_MethodSummary s) => !s.available || s.fee == null
        ? null
        : s.fee == 0
        ? PurchasingStrings.free
        : PurchasingStrings.deliveryFee(s.fee!);

    Widget option(DeliveryMethod method, IconData icon, String body) {
      final summary = _summarise(method, options.value);
      return Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: ReceivingOption(
          icon: icon,
          title: method.label,
          body: body,
          selected: _method == method,
          available: summary.available,
          trailingNote: feeNote(summary),
          unavailableNote: summary.available
              ? null
              : options.isLoading
              ? PurchasingStrings.checking
              : summary.reason ?? PurchasingStrings.unavailable,
          onTap: () => setState(() => _method = method),
        ),
      );
    }

    final sections = <Widget>[
      const PurchasingHeading(PurchasingStrings.selected),
      SurfaceCard(
        padding: const EdgeInsets.all(12),
        child: Column(
          children: [
            for (final (i, item) in items.indexed) ...[
              if (i > 0) const SizedBox(height: 10),
              _ItemLine(item: item),
            ],
          ],
        ),
      ),
      const PurchasingHeading(PurchasingStrings.yourDetails),
      SurfaceCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              user?.fullName ?? '',
              style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
            ),
            Text(user?.phone ?? '', style: type.bodySmall.copyWith(color: palette.textSubtle)),
            const SizedBox(height: AppSpacing.xs),
            Text(
              PurchasingStrings.detailsNote,
              style: type.micro.copyWith(color: palette.textSubtle),
            ),
          ],
        ),
      ),
      const PurchasingHeading(PurchasingStrings.receiving),
      const Padding(padding: EdgeInsets.only(bottom: 10), child: DeliveryLocationCard()),
      option(DeliveryMethod.pickup, Icons.place_outlined, PurchasingStrings.pickupBody),
      option(
        DeliveryMethod.sellerDelivery,
        Icons.local_shipping_outlined,
        PurchasingStrings.sellerDeliveryBody,
      ),
      option(
        DeliveryMethod.platformArranged,
        Icons.airport_shuttle_outlined,
        PurchasingStrings.platformBody,
      ),
      Reveal(
        visible: _method != DeliveryMethod.pickup,
        child: Padding(
          padding: const EdgeInsets.only(top: AppSpacing.xs),
          child: AppTextField(
            label: PurchasingStrings.address,
            hint: PurchasingStrings.addressHint,
            controller: _address,
            textCapitalization: TextCapitalization.sentences,
            validator: (v) => _method == DeliveryMethod.pickup
                ? null
                : Validators.required(v, PurchasingStrings.addressRequired),
          ),
        ),
      ),
      const SizedBox(height: AppSpacing.md),
      AppTextField(
        label: PurchasingStrings.note,
        hint: PurchasingStrings.noteHint,
        controller: _note,
        textCapitalization: TextCapitalization.sentences,
      ),
      if (items.length > 1) ...[
        const SizedBox(height: AppSpacing.md),
        Text(
          PurchasingStrings.oneRequestPerItem,
          style: type.micro.copyWith(color: palette.textSubtle),
        ),
      ],
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: PurchasingStrings.purchaseRequest),
      body: Form(
        key: formKey,
        autovalidateMode: autovalidate,
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          children: [
            for (final (i, section) in sections.indexed)
              i < 10 ? Entrance(delay: AppMotion.staggered(i ~/ 2), child: section) : section,
          ],
        ),
      ),
      bottomNavigationBar: DecoratedBox(
        decoration: BoxDecoration(color: palette.surface, boxShadow: AppShadows.sheet),
        child: SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.screenGutter,
              10,
              AppSpacing.screenGutter,
              8,
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                FormBanner(message: formError),
                Shake(
                  trigger: failedAttempts,
                  child: AppButton.primary(
                    label: items.length > 1
                        ? PurchasingStrings.submitMany(items.length)
                        : PurchasingStrings.submit,
                    loading: submitting,
                    onPressed: items.isEmpty ? null : _submit,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  '${Formats.money(total)} · ${PurchasingStrings.noPayment}',
                  style: type.micro.copyWith(color: palette.textSubtle),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ItemLine extends StatelessWidget {
  const _ItemLine({required this.item});

  final CartItem item;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Row(
      children: [
        SizedBox(width: 48, height: 40, child: NetImage(url: item.photoUrl, radius: 6)),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                item.title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.label.copyWith(color: palette.textStrong),
              ),
              Text(
                item.provider,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
            ],
          ),
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Text(
              Formats.money(item.subtotal),
              style: type.price.copyWith(fontSize: 15, color: palette.textStrong),
            ),
            Text('Qty ${item.quantity}', style: type.micro.copyWith(color: palette.textSubtle)),
          ],
        ),
      ],
    );
  }
}
