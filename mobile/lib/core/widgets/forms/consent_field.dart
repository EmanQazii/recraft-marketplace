import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../selection/selection_mark.dart';

/// A piece of consent text: plain, or a tappable underlined link.
class ConsentPart {
  const ConsentPart(this.text) : onTap = null;
  const ConsentPart.link(this.text, this.onTap);

  final String text;
  final VoidCallback? onTap;
}

/// Figma "ReCraft / Required agreement": a 44 px checkbox target beside consent text with
/// links. As a [FormField] it blocks the form until ticked and shows [requiredMessage].
class ConsentField extends FormField<bool> {
  ConsentField({
    super.key,
    required List<ConsentPart> parts,
    required String requiredMessage,
    super.initialValue = false,
  }) : super(
         validator: (value) => value == true ? null : requiredMessage,
         builder: (field) => _ConsentView(field: field, parts: parts),
       );
}

class _ConsentView extends StatefulWidget {
  const _ConsentView({required this.field, required this.parts});

  final FormFieldState<bool> field;
  final List<ConsentPart> parts;

  @override
  State<_ConsentView> createState() => _ConsentViewState();
}

class _ConsentViewState extends State<_ConsentView> {
  late final List<TapGestureRecognizer?> _recognizers = [
    for (final part in widget.parts)
      part.onTap == null ? null : (TapGestureRecognizer()..onTap = part.onTap),
  ];

  @override
  void dispose() {
    for (final r in _recognizers) {
      r?.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final style = context.type.note.copyWith(color: palette.primary);
    final field = widget.field;
    final checked = field.value ?? false;
    void toggle() => field.didChange(!checked);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        MergeSemantics(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Semantics(
                checked: checked,
                child: InkResponse(
                  onTap: toggle,
                  radius: AppSizes.tapTarget / 2,
                  child: SizedBox.square(
                    dimension: AppSizes.tapTarget,
                    child: Center(
                      child: SelectionMark(selected: checked, error: field.hasError),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: AppSpacing.xxs),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: GestureDetector(
                    onTap: toggle,
                    behavior: HitTestBehavior.opaque,
                    child: Text.rich(
                      TextSpan(
                        style: style,
                        children: [
                          for (var i = 0; i < widget.parts.length; i++)
                            TextSpan(
                              text: widget.parts[i].text,
                              recognizer: _recognizers[i],
                              style: _recognizers[i] == null
                                  ? null
                                  : TextStyle(
                                      color: palette.accent,
                                      decoration: TextDecoration.underline,
                                      decorationColor: palette.accent,
                                    ),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
        Reveal(
          visible: field.hasError,
          child: Padding(
            padding: const EdgeInsets.only(left: AppSizes.tapTarget + AppSpacing.xxs),
            child: Text(
              field.errorText ?? '',
              style: context.type.micro.copyWith(color: palette.danger),
            ),
          ),
        ),
      ],
    );
  }
}
