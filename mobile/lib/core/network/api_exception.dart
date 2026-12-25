import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

/// The one error type the app sees from the network layer.
///
/// The backend always answers errors as
/// `{"error": {"code": "NOT_FOUND", "message": "...", "details": {...} | null}}`
/// (backend/app/core/errors.py). Network problems get local codes so screens handle every
/// failure the same way: switch on [code], show [message].
class ApiException implements Exception {
  const ApiException({required this.code, required this.message, this.statusCode, this.details});

  factory ApiException.fromDio(DioException error) {
    switch (error.type) {
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.receiveTimeout:
      case DioExceptionType.transformTimeout:
        if (error.type == DioExceptionType.connectionTimeout) {
          return ApiException(
            code: timeout,
            message: 'Could not reach ReCraft. Check your connection.${_devHint(error)}',
          );
        }
        return const ApiException(code: timeout, message: 'The server took too long to answer.');
      case DioExceptionType.connectionError:
        return ApiException(
          code: offline,
          message: 'Could not reach ReCraft. Check your connection.${_devHint(error)}',
        );
      case DioExceptionType.cancel:
        return const ApiException(code: cancelled, message: 'The request was cancelled.');
      case DioExceptionType.badCertificate:
      case DioExceptionType.badResponse:
      case DioExceptionType.unknown:
        return ApiException.fromResponse(error.response);
    }
  }

  /// Debug builds only: name the server address tried, so a wrong address is obvious.
  static String _devHint(DioException error) =>
      kDebugMode ? ' (dev: no answer from ${error.requestOptions.uri.origin})' : '';

  factory ApiException.fromResponse(Response<dynamic>? response) {
    final body = response?.data;
    final error = body is Map<String, dynamic> ? body['error'] : null;
    if (error is Map<String, dynamic>) {
      return ApiException(
        code: error['code'] as String? ?? unknown,
        message: error['message'] as String? ?? 'Something went wrong.',
        statusCode: response?.statusCode,
        details: error['details'] as Map<String, dynamic>?,
      );
    }
    return ApiException(
      code: unknown,
      message: 'Something went wrong. Please try again.',
      statusCode: response?.statusCode,
    );
  }

  // Local codes, never sent by the backend.
  static const offline = 'NETWORK_OFFLINE';
  static const timeout = 'NETWORK_TIMEOUT';
  static const cancelled = 'REQUEST_CANCELLED';
  static const unknown = 'UNKNOWN_ERROR';

  /// A backend code from the registry (`GET /meta/error-codes`) or a local code above.
  final String code;

  /// Safe to show to the user.
  final String message;
  final int? statusCode;

  /// Extra data, e.g. per-field validation errors.
  final Map<String, dynamic>? details;

  bool get isNetwork => code == offline || code == timeout;

  /// Per-field messages from a `VALIDATION_ERROR`, keyed by the request field name
  /// (`{"errors": [{"loc": ["body", "phone"], "msg": "..."}]}` becomes `{"phone": "..."}`).
  Map<String, String> get fieldErrors {
    final errors = details?['errors'];
    if (errors is! List) return const {};
    final result = <String, String>{};
    for (final error in errors.whereType<Map<String, dynamic>>()) {
      final loc = error['loc'];
      final msg = error['msg'];
      if (loc is List && loc.isNotEmpty && msg is String) {
        result.putIfAbsent('${loc.last}', () => msg.replaceFirst('Value error, ', ''));
      }
    }
    return result;
  }

  @override
  String toString() => 'ApiException($code, $statusCode): $message';
}
