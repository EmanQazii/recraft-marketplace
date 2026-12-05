import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/form_section.dart';
import '../../../../core/widgets/forms/app_text_field.dart';
import '../../../../core/widgets/forms/switch_row.dart';
import '../../../auth/application/session_controller.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';
import '../widgets/location_field.dart';
import '../widgets/step_intro.dart';

/// Figma "Provider application · 2 Personal information", without the phone and email codes
/// (verification is future work in the project scope; providers are verified by admin
/// review). Shows the account's contact details, and adds the location pin and delivery
/// settings the backend needs for both roles.
class DetailsStep extends ConsumerWidget {
  const DetailsStep({super.key, required this.form});

  final ApplicationForm form;

  static String? _fee(String? v) {
    final n = int.tryParse(v?.trim() ?? '');
    return n == null || n < 0 ? ApplyStrings.feeInvalid : null;
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).value;
    final digits = [FilteringTextInputFormatter.digitsOnly];
    final sections = <Widget>[
      FormSection(
        title: ApplyStrings.contact,
        note: ApplyStrings.contactNote,
        children: [
          _ContactLine(icon: Icons.person_outline, text: user?.fullName ?? ''),
          _ContactLine(icon: Icons.phone_outlined, text: user?.phone ?? ''),
          _ContactLine(icon: Icons.mail_outline, text: user?.email ?? ''),
        ],
      ),
      FormSection(
        title: ApplyStrings.location,
        note: ApplyStrings.locationNote,
        children: [
          LocationField(form: form),
          AppTextField(
            label: ApplyStrings.city,
            hint: ApplyStrings.cityHint,
            controller: form.city,
            textCapitalization: TextCapitalization.words,
            validator: (v) => (v?.trim().length ?? 0) < 2 ? ApplyStrings.nameRequired : null,
          ),
          AppTextField(
            label: ApplyStrings.address,
            hint: ApplyStrings.addressHint,
            controller: form.address,
            textCapitalization: TextCapitalization.words,
          ),
        ],
      ),
      FormSection(
        title: ApplyStrings.delivery,
        children: [
          SwitchRow(
            title: ApplyStrings.offersDelivery,
            subtitle: ApplyStrings.offersDeliveryNote,
            value: form.offersDelivery,
            onChanged: form.setDelivery,
          ),
          Reveal(
            visible: form.offersDelivery,
            child: Column(
              children: [
                AppTextField(
                  label: ApplyStrings.radius,
                  controller: form.radius,
                  keyboardType: TextInputType.number,
                  inputFormatters: digits,
                  validator: (v) {
                    if (!form.offersDelivery) return null;
                    final n = int.tryParse(v?.trim() ?? '');
                    return n == null || n < 1 || n > 500 ? ApplyStrings.radiusInvalid : null;
                  },
                ),
                const SizedBox(height: 14),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: AppTextField(
                        label: ApplyStrings.baseFee,
                        controller: form.baseFee,
                        keyboardType: TextInputType.number,
                        inputFormatters: digits,
                        validator: (v) => form.offersDelivery ? _fee(v) : null,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: AppTextField(
                        label: ApplyStrings.feePerKm,
                        controller: form.feePerKm,
                        keyboardType: TextInputType.number,
                        inputFormatters: digits,
                        validator: (v) => form.offersDelivery ? _fee(v) : null,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const StepIntro(title: ApplyStrings.detailsTitle, body: ApplyStrings.detailsBody),
        for (final (i, s) in sections.indexed) ...[
          const SizedBox(height: 14),
          Entrance(delay: AppMotion.staggered(i + 1), child: s),
        ],
      ],
    );
  }
}

class _ContactLine extends StatelessWidget {
  const _ContactLine({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Row(
      children: [
        Icon(icon, size: 20, color: palette.primary),
        const SizedBox(width: 10),
        Expanded(
          child: Text(text, style: context.type.bodySmall.copyWith(color: palette.textStrong)),
        ),
      ],
    );
  }
}
