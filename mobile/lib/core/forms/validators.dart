/// Form validators that mirror the backend rules (backend/app/schemas/auth.py), so most
/// mistakes are caught before a request is sent. Each returns an error message or null.
abstract final class Validators {
  static final _email = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

  /// Backend: digits with an optional leading +, 10 to 15 digits; spaces and dashes ignored.
  static final _phone = RegExp(r'^\+?\d{10,15}$');

  static String? required(String? value, String message) =>
      (value == null || value.trim().isEmpty) ? message : null;

  static String? fullName(String? value) {
    final name = (value ?? '').trim().split(RegExp(r'\s+')).join(' ');
    if (name.isEmpty) return 'Enter your full name.';
    if (name.length < 2) return 'Name is too short.';
    if (name.length > 120) return 'Name is too long.';
    return null;
  }

  static String? email(String? value) {
    final email = (value ?? '').trim();
    if (email.isEmpty) return 'Enter your email address.';
    if (!_email.hasMatch(email)) return 'Enter a valid email address.';
    return null;
  }

  static String normalisePhone(String value) => value.replaceAll(RegExp(r'[\s-]'), '');

  static String? phone(String? value) {
    final phone = normalisePhone(value ?? '');
    if (phone.isEmpty) return 'Enter your phone number.';
    if (!_phone.hasMatch(phone)) return 'Use 10 to 15 digits, e.g. 03001234567.';
    return null;
  }

  /// Sign-up password: every [PasswordRule] must pass (8+ characters, a number, a symbol).
  static String? newPassword(String? value) {
    final password = value ?? '';
    if (password.isEmpty) return 'Create a password.';
    if (password.length > 128) return 'Use at most 128 characters.';
    if (!PasswordRule.values.every((rule) => rule.isMet(password))) {
      return 'Your password needs everything listed below.';
    }
    return null;
  }

  static String? matches(String? value, String other) {
    if ((value ?? '').isEmpty) return 'Re-enter your password.';
    return value == other ? null : 'Passwords do not match.';
  }
}

/// The sign-up password requirements (Figma: "Use 8+ characters, a number and a symbol").
enum PasswordRule {
  length('8+ characters'),
  number('A number'),
  symbol('A symbol');

  const PasswordRule(this.label);

  final String label;

  bool isMet(String password) => switch (this) {
    PasswordRule.length => password.length >= 8,
    PasswordRule.number => password.contains(RegExp(r'\d')),
    PasswordRule.symbol => password.contains(RegExp(r'[^A-Za-z0-9\s]')),
  };
}
