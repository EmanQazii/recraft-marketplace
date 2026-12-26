import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// Figma dropdown field ("Select category ⌄"): a label over a field-styled button that
/// opens a picker. Takes part in `Form` validation, so a required choice left empty shows
/// [requiredMessage] under it like a text field would.
class SelectField extends StatelessWidget {
  const SelectField({
    super.key,
    required this.label,
    required this.hint,
    required this.value,
    required this.onTap,
    this.requiredMessage,
    this.errorText,
  });

  final String label;
  final String hint;

  /// The chosen option's text, or null for none.
  final String? value;
  final VoidCallback onTap;

  /// Non-null makes the field required.
  final String? requiredMessage;

  /// An error from the server.
  final String? errorText;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return FormField<String>(
      validator: (_) => requiredMessage != null && value == null ? requiredMessage : null,
      builder: (state) {
        final error = errorText ?? state.errorText;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(label, style: type.label.copyWith(color: palette.textStrong)),
            const SizedBox(height: AppSpacing.xs),
            Semantics(
              button: true,
              label: label,
              value: value,
              child: PressScale(
                pressedScale: 0.98,
                child: Material(
                  color: palette.well,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(AppRadii.field),
                    side: error != null
                        ? BorderSide(color: palette.danger, width: 1.5)
                        : BorderSide(color: palette.line.withValues(alpha: 0.7)),
                  ),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(AppRadii.field),
                    onTap: () {
                      FocusScope.of(context).unfocus();
                      onTap();
                    },
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(minHeight: AppSizes.fieldHeight),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        child: Row(
                          children: [
                            Expanded(
                              child: AnimatedSwitcher(
                                duration: AppMotion.fast,
                                layoutBuilder: (current, previous) => Stack(
                                  alignment: Alignment.centerLeft,
                                  children: [...previous, ?current],
                                ),
                                child: Text(
                                  value ?? hint,
                                  key: ValueKey(value),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: type.body.copyWith(
                                    color: value == null ? palette.textSubtle : palette.textStrong,
                                  ),
                                ),
                              ),
                            ),
                            AppIcon(AppAssets.iconChevronDown, size: 17, color: palette.textSubtle),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
            if (error != null)
              Padding(
                padding: const EdgeInsets.only(top: 6, left: 4),
                child: Text(error, style: type.micro.copyWith(color: palette.danger)),
              ),
          ],
        );
      },
    );
  }
}
