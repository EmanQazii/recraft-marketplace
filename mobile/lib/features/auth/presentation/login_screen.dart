import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/forms/form_submitter.dart';
import '../../../core/forms/validators.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/buttons/app_text_link.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/layout/brand_header.dart';
import '../../../core/widgets/layout/entry_layout.dart';
import '../application/session_controller.dart';
import '../auth_strings.dart';
import 'widgets/auth_switch_prompt.dart';
import 'widgets/screen_intro.dart';

/// Figma "ReCraft · Log In" (node 38:294), signing in with `POST /auth/login`.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> with FormSubmitter {
  final _email = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() => submitForm(() async {
    await ref
        .read(sessionProvider.notifier)
        .signIn(email: _email.text.trim(), password: _password.text);
    if (mounted) context.go(AppRoutes.home);
  });

  void _forgotPassword() => showMessageSheet(
    context,
    title: AuthStrings.forgotTitle,
    message: AuthStrings.forgotBody,
    actionLabel: AppStrings.gotIt,
    icon: Icons.lock_reset_rounded,
  );

  @override
  Widget build(BuildContext context) {
    return EntryLayout(
      header: const BrandHeader(showBack: true, showLockup: false),
      hangingTag: true,
      bodyTop: 28,
      body: Column(
        children: [
          const ScreenIntro(
            title: AuthStrings.logInTitle,
            body: AuthStrings.logInBody,
            large: true,
          ),
          const SizedBox(height: AppSpacing.lg),
          Entrance(
            delay: AppMotion.staggered(3),
            child: Shake(
              trigger: failedAttempts,
              child: Form(
                key: formKey,
                autovalidateMode: autovalidate,
                child: AutofillGroup(
                  child: Column(
                    children: [
                      AppTextField(
                        label: AuthStrings.email,
                        hint: AuthStrings.emailHint,
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                        autofillHints: const [AutofillHints.email],
                        validator: Validators.email,
                        errorText: fieldError('email'),
                        onChanged: (_) => clearFieldError('email'),
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      AppTextField(
                        label: AuthStrings.password,
                        hint: AuthStrings.passwordHint,
                        controller: _password,
                        obscure: true,
                        textInputAction: TextInputAction.done,
                        autofillHints: const [AutofillHints.password],
                        validator: (v) => Validators.required(v, AuthStrings.enterPassword),
                        errorText: fieldError('password'),
                        onChanged: (_) => clearFieldError('password'),
                        onSubmitted: (_) => _submit(),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          Align(
            alignment: Alignment.centerRight,
            child: Padding(
              padding: const EdgeInsets.only(top: AppSpacing.xs),
              child: AppTextLink(label: AuthStrings.forgotPassword, onPressed: _forgotPassword),
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          FormBanner(message: formError),
          Entrance(
            delay: AppMotion.staggered(4),
            child: AppButton.primary(
              label: AuthStrings.logIn,
              loading: submitting,
              onPressed: _submit,
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          Entrance(
            delay: AppMotion.staggered(5),
            offset: Offset.zero,
            child: AuthSwitchPrompt(
              question: AuthStrings.newHere,
              action: AuthStrings.createAccountLink,
              onPressed: () => context.pushReplacement(AppRoutes.register),
            ),
          ),
        ],
      ),
    );
  }
}
