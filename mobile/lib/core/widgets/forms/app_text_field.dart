import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../constants/app_assets.dart';
import '../../constants/app_strings.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// Figma "ReCraft / Form field": a persistent label above a 52 px cream input with an olive
/// outline. [obscure] gives the "Password hidden" variant with a 44 px show/hide toggle.
///
/// The label takes the brand colour while the field has focus, and the border thickens; both
/// come from the theme so the field follows a palette change.
class AppTextField extends StatefulWidget {
  const AppTextField({
    super.key,
    required this.label,
    this.hint,
    this.controller,
    this.focusNode,
    this.validator,
    this.errorText,
    this.keyboardType,
    this.textInputAction,
    this.autofillHints,
    this.inputFormatters,
    this.textCapitalization = TextCapitalization.none,
    this.obscure = false,
    this.enabled = true,
    this.onChanged,
    this.onSubmitted,
    this.maxLines = 1,
    this.minLines,
  });

  final String label;
  final String? hint;
  final TextEditingController? controller;
  final FocusNode? focusNode;
  final FormFieldValidator<String>? validator;

  /// An error from outside the form, e.g. "This email is already registered" from the server.
  final String? errorText;
  final TextInputType? keyboardType;
  final TextInputAction? textInputAction;
  final Iterable<String>? autofillHints;
  final List<TextInputFormatter>? inputFormatters;
  final TextCapitalization textCapitalization;

  /// Hide the text, with a toggle to show it (passwords).
  final bool obscure;
  final bool enabled;
  final ValueChanged<String>? onChanged;
  final ValueChanged<String>? onSubmitted;

  /// More than 1 (or null to grow) for notes and descriptions.
  final int? maxLines;
  final int? minLines;

  @override
  State<AppTextField> createState() => _AppTextFieldState();
}

class _AppTextFieldState extends State<AppTextField> {
  late final FocusNode _focus = widget.focusNode ?? FocusNode();
  late bool _hidden = widget.obscure;

  @override
  void initState() {
    super.initState();
    _focus.addListener(_onFocus);
  }

  void _onFocus() => setState(() {});

  @override
  void dispose() {
    _focus.removeListener(_onFocus);
    if (widget.focusNode == null) _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        AnimatedDefaultTextStyle(
          duration: AppMotion.fast,
          style: type.label.copyWith(color: _focus.hasFocus ? palette.textStrong : palette.primary),
          child: Text(widget.label),
        ),
        const SizedBox(height: AppSpacing.xs),
        TextFormField(
          controller: widget.controller,
          focusNode: _focus,
          validator: widget.validator,
          enabled: widget.enabled,
          obscureText: _hidden,
          enableSuggestions: !widget.obscure,
          autocorrect: !widget.obscure,
          keyboardType: widget.keyboardType,
          textInputAction: widget.textInputAction,
          autofillHints: widget.autofillHints,
          inputFormatters: widget.inputFormatters,
          textCapitalization: widget.textCapitalization,
          onChanged: widget.onChanged,
          onFieldSubmitted: widget.onSubmitted,
          maxLines: widget.obscure ? 1 : widget.maxLines,
          minLines: widget.minLines,
          style: type.body.copyWith(color: palette.textStrong),
          decoration: InputDecoration(
            hintText: widget.hint,
            errorText: widget.errorText,
            constraints: const BoxConstraints(minHeight: AppSizes.fieldHeight),
            suffixIcon: widget.obscure ? _VisibilityToggle(hidden: _hidden, onTap: _toggle) : null,
          ),
        ),
      ],
    );
  }

  void _toggle() => setState(() => _hidden = !_hidden);
}

class _VisibilityToggle extends StatelessWidget {
  const _VisibilityToggle({required this.hidden, required this.onTap});

  final bool hidden;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: hidden ? AppStrings.showPassword : AppStrings.hidePassword,
      onPressed: onTap,
      constraints: const BoxConstraints.tightFor(
        width: AppSizes.tapTarget,
        height: AppSizes.tapTarget,
      ),
      icon: AnimatedSwitcher(
        duration: AppMotion.fast,
        transitionBuilder: (child, animation) => ScaleTransition(
          scale: animation,
          child: FadeTransition(opacity: animation, child: child),
        ),
        child: AppIcon(hidden ? AppAssets.iconEye : AppAssets.iconEyeOff, key: ValueKey(hidden)),
      ),
    );
  }
}
