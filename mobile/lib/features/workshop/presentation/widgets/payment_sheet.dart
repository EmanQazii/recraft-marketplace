import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../../../core/widgets/selection/choice_pill.dart';
import '../../workshop_strings.dart';

/// A payment the craftsman says they received.
typedef PaymentEntry = ({String kind, int amount, String? note});

/// Records cash received from the buyer: the advance or another payment. Completes with the
/// entry, or null.
Future<PaymentEntry?> showPaymentSheet(BuildContext context) {
  return showModalBottomSheet<PaymentEntry>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => const _PaymentSheet(),
  );
}

class _PaymentSheet extends StatefulWidget {
  const _PaymentSheet();

  @override
  State<_PaymentSheet> createState() => _PaymentSheetState();
}

class _PaymentSheetState extends State<_PaymentSheet> {
  final _amount = TextEditingController();
  final _note = TextEditingController();
  String _kind = 'advance';

  @override
  void dispose() {
    _amount.dispose();
    _note.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final amount = int.tryParse(_amount.text.trim()) ?? 0;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SheetTitle(WorkshopStrings.paymentTitle),
              Text(
                WorkshopStrings.paymentBody,
                style: context.type.bodySmall.copyWith(color: context.palette.textSubtle),
              ),
              const SizedBox(height: AppSpacing.md),
              Wrap(
                spacing: 6,
                children: [
                  for (final (kind, label) in const [
                    ('advance', WorkshopStrings.advance),
                    ('other', WorkshopStrings.otherPayment),
                  ])
                    ChoicePill(
                      label: label,
                      selected: _kind == kind,
                      onTap: () => setState(() => _kind = kind),
                    ),
                ],
              ),
              const SizedBox(height: AppSpacing.sm),
              AppTextField(
                label: WorkshopStrings.amount,
                controller: _amount,
                keyboardType: TextInputType.number,
                inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: AppSpacing.sm),
              AppTextField(
                label: WorkshopStrings.paymentNote,
                controller: _note,
                textCapitalization: TextCapitalization.sentences,
              ),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(
                label: WorkshopStrings.save,
                onPressed: amount <= 0
                    ? null
                    : () {
                        final note = _note.text.trim();
                        Navigator.pop(context, (
                          kind: _kind,
                          amount: amount,
                          note: note.isEmpty ? null : note,
                        ));
                      },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
