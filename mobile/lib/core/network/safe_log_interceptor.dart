import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

/// Development logging of API traffic that never prints secrets or contact details:
/// passwords, tokens, the Authorization header and phone numbers are replaced with
/// `[hidden]`, wherever they sit in a request or response, and phone-like digit runs inside
/// free text (notes, chat messages) are masked too.
class SafeLogInterceptor extends Interceptor {
  SafeLogInterceptor({void Function(String line)? log}) : _log = log ?? debugPrint;

  final void Function(String line) _log;

  static const hidden = '[hidden]';

  /// Keys whose values are never printed, matched in lower case.
  static const _secretKeys = {
    'password',
    'new_password',
    'current_password',
    'confirm_password',
    'access_token',
    'refresh_token',
    'token',
    'authorization',
    'phone',
    'contact_phone',
    'transporter_phone',
  };

  /// Ten or more digits, allowing a leading + and spaces or dashes between them.
  static final _phoneLike = RegExp(r'\+?\d(?:[\s-]?\d){9,}');

  /// [value] with every secret replaced, for printing.
  static Object? redact(Object? value) {
    if (value is Map) {
      return {
        for (final entry in value.entries)
          entry.key: _secretKeys.contains('${entry.key}'.toLowerCase())
              ? hidden
              : redact(entry.value),
      };
    }
    if (value is List) return [for (final item in value) redact(item)];
    if (value is String) return value.replaceAll(_phoneLike, hidden);
    if (value is FormData) {
      return '<form data: ${value.fields.length} fields, ${value.files.length} files>';
    }
    return value;
  }

  String _show(Object? value) {
    final clean = redact(value);
    if (clean is Map || clean is List) {
      try {
        return const JsonEncoder.withIndent('  ').convert(clean);
      } on Object {
        return '$clean';
      }
    }
    return '$clean';
  }

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    _log('--> ${options.method} ${options.uri}');
    if (options.data != null) _log(_show(options.data));
    handler.next(options);
  }

  @override
  void onResponse(Response<dynamic> response, ResponseInterceptorHandler handler) {
    _log(
      '<-- ${response.statusCode} ${response.requestOptions.method} ${response.requestOptions.uri}',
    );
    if (response.data != null) _log(_show(response.data));
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    final status = err.response?.statusCode;
    _log('<-- ${status ?? err.type.name} ${err.requestOptions.method} ${err.requestOptions.uri}');
    if (err.response?.data != null) _log(_show(err.response!.data));
    if (err.error != null) _log('${err.error}');
    handler.next(err);
  }
}
