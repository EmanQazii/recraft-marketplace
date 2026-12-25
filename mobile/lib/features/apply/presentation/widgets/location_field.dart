import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/location/device_location.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';

/// The location pin: from the phone's position, or the centre of the city chosen above. Blocks the
/// step until a pin is set.
class LocationField extends ConsumerStatefulWidget {
  const LocationField({super.key, required this.form});

  final ApplicationForm form;

  @override
  ConsumerState<LocationField> createState() => _LocationFieldState();
}

class _LocationFieldState extends ConsumerState<LocationField> {
  bool _locating = false;
  String? _failure;

  Future<void> _locate(FormFieldState<Object> field) async {
    setState(() {
      _locating = true;
      _failure = null;
    });
    try {
      final pin = await ref.read(deviceLocationProvider).current();
      widget.form.setPin(pin, PinSource.device);
      field.didChange(pin);
    } on LocationFailure catch (e) {
      if (mounted) setState(() => _failure = e.message);
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final form = widget.form;
    return FormField<Object>(
      initialValue: form.pin,
      validator: (_) => form.pin == null ? ApplyStrings.pinRequired : null,
      builder: (field) {
        final status = switch (form.pinSource) {
          PinSource.device => ApplyStrings.pinFromDevice,
          PinSource.city => ApplyStrings.pinFromCity(form.city.text.trim()),
          PinSource.profile => ApplyStrings.pinSaved,
          null => null,
        };
        final message = _failure ?? field.errorText;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AppButton.secondary(
              label: _locating ? ApplyStrings.locating : ApplyStrings.useMyLocation,
              icon: Icons.my_location,
              loading: _locating,
              onPressed: () => _locate(field),
            ),
            Reveal(
              visible: status != null,
              child: Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.place_outlined, size: 18, color: palette.primary),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            status ?? '',
                            style: type.note.copyWith(
                              fontWeight: FontWeight.w600,
                              color: palette.primary,
                            ),
                          ),
                          if (form.pinSource == PinSource.city)
                            Text(
                              ApplyStrings.cityCentreNote,
                              style: type.micro.copyWith(color: palette.textSubtle),
                            ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            Reveal(
              visible: message != null,
              child: Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(message ?? '', style: type.note.copyWith(color: palette.danger)),
              ),
            ),
          ],
        );
      },
    );
  }
}
