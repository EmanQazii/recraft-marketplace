import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/buttons/app_text_link.dart';

/// "Already have an account? Log In" / "New to ReCraft? Create Account".
class AuthSwitchPrompt extends StatelessWidget {
  const AuthSwitchPrompt({
    super.key,
    required this.question,
    required this.action,
    required this.onPressed,
  });

  final String question;
  final String action;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      alignment: WrapAlignment.center,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 1,
      children: [
        Text(
          question,
          style: context.type.bodySmall.copyWith(color: context.palette.textStrong),
        ),
        AppTextLink(label: action, onPressed: onPressed),
      ],
    );
  }
}
