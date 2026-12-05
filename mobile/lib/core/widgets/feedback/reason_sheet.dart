import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../buttons/app_button.dart';

/// Asks to confirm an action that may carry a reason (cancel an order, decline a request).
/// Completes with the reason, '' when none was given and none was needed, or null when the
/// user backs out.
Future<String?> showReasonSheet(
  BuildContext context, {
  required String title,
  required String message,
  required String confirmLabel,
  required String cancelLabel,
  required String hint,
  bool reasonRequired = false,
}) {
  return showModalBottomSheet<String>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => _ReasonSheet(
      title: title,
      message: message,
      confirmLabel: confirmLabel,
      cancelLabel: cancelLabel,
      hint: hint,
      reasonRequired: reasonRequired,
    ),
  );
}

class _ReasonSheet extends StatefulWidget {
  const _ReasonSheet({
    required this.title,
    required this.message,
    required this.confirmLabel,
    required this.cancelLabel,
    required this.hint,
    required this.reasonRequired,
  });

  final String title;
  final String message;
  final String confirmLabel;
  final String cancelLabel;
  final String hint;
  final bool reasonRequired;

  @override
  State<_ReasonSheet> createState() => _ReasonSheetState();
}

class _ReasonSheetState extends State<_ReasonSheet> {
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
    final missing = widget.reasonRequired && _reason.text.trim().isEmpty;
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
                widget.title,
                style: type.headline.copyWith(fontSize: 24, color: palette.textStrong),
              ),
              const SizedBox(height: 10),
              Text(widget.message, style: type.bodySmall.copyWith(color: palette.textSubtle)),
              const SizedBox(height: AppSpacing.md),
              TextField(
                controller: _reason,
                onChanged: (_) => setState(() {}),
                maxLines: 2,
                maxLength: 500,
                textCapitalization: TextCapitalization.sentences,
                decoration: InputDecoration(hintText: widget.hint, counterText: ''),
              ),
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(
                label: widget.confirmLabel,
                onPressed: missing ? null : () => Navigator.pop(context, _reason.text.trim()),
              ),
              const SizedBox(height: 10),
              AppButton.secondary(
                label: widget.cancelLabel,
                onPressed: () => Navigator.pop(context),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
