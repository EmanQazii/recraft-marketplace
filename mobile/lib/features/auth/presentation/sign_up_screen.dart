import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/forms/form_submitter.dart';
import '../../../core/forms/validators.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/forms/consent_field.dart';
import '../../../core/widgets/layout/brand_header.dart';
import '../../../core/widgets/layout/entry_layout.dart';
import '../application/session_controller.dart';
import '../auth_strings.dart';
import '../data/auth_user.dart';
import 'widgets/auth_switch_prompt.dart';
import 'widgets/password_rules.dart';
import 'widgets/screen_intro.dart';

/// Figma "ReCraft · Sign Up" (node 38:283), creating the account with `POST /auth/register`.
///
/// Differences from the frame, both required by the backend or for clarity:
/// * a Phone Number field, because the backend requires `phone`;
/// * the static password hint is a live checklist of the same three rules.
class SignUpScreen extends ConsumerStatefulWidget {
  const SignUpScreen({super.key});

  @override
  ConsumerState<SignUpScreen> createState() => _SignUpScreenState();
}

class _SignUpScreenState extends ConsumerState<SignUpScreen> with FormSubmitter {
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();

  @override
  void initState() {
    super.initState();
    // Rebuild the password checklist as the user types.
    _password.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    for (final c in [_name, _email, _phone, _password, _confirm]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() => submitForm(() async {
    await ref
        .read(sessionProvider.notifier)
        .signUp(
          RegisterRequest(
            fullName: _name.text.trim(),
            phone: Validators.normalisePhone(_phone.text),
            email: _email.text.trim(),
            password: _password.text,
          ),
        );
    if (mounted) context.go(AppRoutes.onboarding);
  }, codeFields: const {'EMAIL_TAKEN': 'email'});

  void _showPolicy(String title) => showMessageSheet(
    context,
    title: title,
    message: AuthStrings.policySheetBody,
    actionLabel: AppStrings.gotIt,
    icon: Icons.description_outlined,
  );

  @override
  Widget build(BuildContext context) {
    final fields = <Widget>[
      AppTextField(
        label: AuthStrings.fullName,
        hint: AuthStrings.fullNameHint,
        controller: _name,
        textCapitalization: TextCapitalization.words,
        textInputAction: TextInputAction.next,
        autofillHints: const [AutofillHints.name],
        validator: Validators.fullName,
        errorText: fieldError('full_name'),
        onChanged: (_) => clearFieldError('full_name'),
      ),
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
      AppTextField(
        label: AuthStrings.phone,
        hint: AuthStrings.phoneHint,
        controller: _phone,
        keyboardType: TextInputType.phone,
        textInputAction: TextInputAction.next,
        autofillHints: const [AutofillHints.telephoneNumber],
        inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[\d+\s-]'))],
        validator: Validators.phone,
        errorText: fieldError('phone'),
        onChanged: (_) => clearFieldError('phone'),
      ),
      Column(
        children: [
          AppTextField(
            label: AuthStrings.password,
            hint: AuthStrings.newPasswordHint,
            controller: _password,
            obscure: true,
            textInputAction: TextInputAction.next,
            autofillHints: const [AutofillHints.newPassword],
            validator: Validators.newPassword,
            errorText: fieldError('password'),
            onChanged: (_) => clearFieldError('password'),
          ),
          const SizedBox(height: AppSpacing.xs),
          Align(
            alignment: Alignment.centerLeft,
            child: PasswordRules(password: _password.text, highlightMissing: failedAttempts > 0),
          ),
        ],
      ),
      AppTextField(
        label: AuthStrings.confirmPassword,
        hint: AuthStrings.confirmPasswordHint,
        controller: _confirm,
        obscure: true,
        textInputAction: TextInputAction.done,
        validator: (v) => Validators.matches(v, _password.text),
        onSubmitted: (_) => _submit(),
      ),
    ];

    return EntryLayout(
      header: const BrandHeader(showBack: true, showLockup: false),
      hangingTag: true,
      bodyTop: 28,
      body: Column(
        children: [
          const ScreenIntro(title: AuthStrings.signUpTitle, body: AuthStrings.signUpBody),
          const SizedBox(height: 20),
          Shake(
            trigger: failedAttempts,
            child: Form(
              key: formKey,
              autovalidateMode: autovalidate,
              child: AutofillGroup(
                child: Column(
                  children: [
                    for (var i = 0; i < fields.length; i++) ...[
                      if (i > 0) const SizedBox(height: AppSpacing.sm),
                      Entrance(delay: AppMotion.staggered(3 + i), child: fields[i]),
                    ],
                    const SizedBox(height: AppSpacing.md),
                    Entrance(
                      delay: AppMotion.staggered(3 + fields.length),
                      child: ConsentField(
                        requiredMessage: AuthStrings.agreeRequired,
                        parts: [
                          const ConsentPart(AuthStrings.agreeStart),
                          ConsentPart.link(
                            AuthStrings.terms,
                            () => _showPolicy(AuthStrings.termsSheetTitle),
                          ),
                          const ConsentPart(AuthStrings.agreeMiddle),
                          ConsentPart.link(
                            AuthStrings.privacy,
                            () => _showPolicy(AuthStrings.privacySheetTitle),
                          ),
                          const ConsentPart(AuthStrings.agreeEnd),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
      footer: Column(
        children: [
          FormBanner(message: formError),
          AppButton.primary(
            label: AuthStrings.createAccount,
            loading: submitting,
            onPressed: _submit,
          ),
          const SizedBox(height: AppSpacing.md),
          AuthSwitchPrompt(
            question: AuthStrings.haveAccount,
            action: AuthStrings.logIn,
            onPressed: () => context.pushReplacement(AppRoutes.login),
          ),
        ],
      ),
    );
  }
}
