import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../seller_strings.dart';

/// Asks for a new delivery fee for a seller-delivered request (backend O3). Completes with
/// the fee and an optional reason, or null.
Future<(int, String?)?> showFeeSheet(BuildContext context, {required int current}) {
  return showModalBottomSheet<(int, String?)>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => _FeeSheet(current: current),
  );
}

class _FeeSheet extends StatefulWidget {
  const _FeeSheet({required this.current});

  final int current;

  @override
  State<_FeeSheet> createState() => _FeeSheetState();
}

class _FeeSheetState extends State<_FeeSheet> {
  late final _fee = TextEditingController(text: '${widget.current}');
  final _reason = TextEditingController();

  @override
  void dispose() {
    _fee.dispose();
    _reason.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final fee = int.tryParse(_fee.text.trim());
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SheetTitle(SellerStrings.feeTitle),
              Text(
                SellerStrings.feeBody,
                style: context.type.bodySmall.copyWith(color: palette.textSubtle),
              ),
              const SizedBox(height: AppSpacing.md),
              AppTextField(
                label: SellerStrings.newFee,
                controller: _fee,
                keyboardType: TextInputType.number,
                inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: AppSpacing.sm),
              AppTextField(
                label: SellerStrings.feeReason,
                hint: SellerStrings.feeReasonHint,
                controller: _reason,
                textCapitalization: TextCapitalization.sentences,
              ),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(
                label: SellerStrings.sendFee,
                onPressed: fee == null || fee == widget.current
                    ? null
                    : () {
                        final reason = _reason.text.trim();
                        Navigator.pop(context, (fee, reason.isEmpty ? null : reason));
                      },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
