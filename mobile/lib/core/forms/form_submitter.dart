import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../network/api_exception.dart';

/// Shared submit behaviour for forms that call the backend. Mix into a form screen's
/// [State], wrap the fields in `Form(key: formKey, autovalidateMode: autovalidate)` and call
/// [submitForm]. It:
///
/// * validates locally first and sends nothing if a field is wrong;
/// * tracks [submitting] for the button's loading state;
/// * puts backend validation errors under their fields ([fieldError]) and any other error
///   in [formError] for a banner;
/// * counts [failedAttempts], which drives a `Shake` and turns on live validation.
mixin FormSubmitter<T extends StatefulWidget> on State<T> {
  final formKey = GlobalKey<FormState>();
  bool submitting = false;
  String? formError;
  Map<String, String> _fieldErrors = const {};
  int failedAttempts = 0;

  AutovalidateMode get autovalidate =>
      failedAttempts > 0 ? AutovalidateMode.onUserInteraction : AutovalidateMode.disabled;

  /// The server's message for the request field [name], if it rejected it.
  String? fieldError(String name) => _fieldErrors[name];

  /// Call from a field's onChanged so a server error disappears once the user edits it.
  void clearFieldError(String name) {
    if (_fieldErrors.containsKey(name)) {
      setState(() => _fieldErrors = {..._fieldErrors}..remove(name));
    }
  }

  /// Runs [action] if the form is valid. [codeFields] sends whole-request error codes to a
  /// field instead of the banner, e.g. `{'EMAIL_TAKEN': 'email'}`.
  Future<void> submitForm(
    Future<void> Function() action, {
    Map<String, String> codeFields = const {},
  }) async {
    if (submitting) return;
    FocusScope.of(context).unfocus();
    setState(() {
      formError = null;
      _fieldErrors = const {};
    });
    if (!(formKey.currentState?.validate() ?? false)) {
      _fail();
      return;
    }
    setState(() => submitting = true);
    try {
      await action();
    } on ApiException catch (error) {
      if (!mounted) return;
      final fields = {...error.fieldErrors};
      final field = codeFields[error.code];
      if (field != null) fields[field] = error.message;
      setState(() {
        _fieldErrors = fields;
        formError = fields.isEmpty ? error.message : null;
      });
      _fail();
    } finally {
      if (mounted) setState(() => submitting = false);
    }
  }

  void _fail() {
    HapticFeedback.mediumImpact();
    setState(() => failedAttempts++);
  }
}
