import 'package:flutter/foundation.dart';

/// The signed-in user's own account (backend `UserOut`).
@immutable
class AuthUser {
  const AuthUser({
    required this.id,
    required this.email,
    required this.fullName,
    required this.phone,
    required this.isAdmin,
  });

  factory AuthUser.fromJson(Map<String, dynamic> json) => AuthUser(
    id: json['id'] as int,
    email: json['email'] as String,
    fullName: json['full_name'] as String,
    phone: json['phone'] as String,
    isAdmin: json['is_admin'] as bool? ?? false,
  );

  final int id;
  final String email;
  final String fullName;
  final String phone;
  final bool isAdmin;

  String get firstName => fullName.split(' ').first;

  @override
  bool operator ==(Object other) => other is AuthUser && other.id == id && other.email == email;

  @override
  int get hashCode => Object.hash(id, email);
}

/// What `POST /auth/register` needs.
@immutable
class RegisterRequest {
  const RegisterRequest({
    required this.fullName,
    required this.phone,
    required this.email,
    required this.password,
  });

  final String fullName;
  final String phone;
  final String email;
  final String password;

  Map<String, Object> toJson() => {
    'full_name': fullName,
    'phone': phone,
    'email': email,
    'password': password,
  };
}
