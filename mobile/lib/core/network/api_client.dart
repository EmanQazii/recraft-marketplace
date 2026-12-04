import 'package:dio/dio.dart';

import 'api_exception.dart';
import 'auth_interceptor.dart';

/// Turns a JSON body into a typed model, e.g. `UserProfile.fromJson`.
typedef JsonDecoder<T> = T Function(Object? json);

/// The single channel from the app to the backend. Feature repositories call these methods
/// and get typed results or an [ApiException]; no screen touches Dio directly.
class ApiClient {
  ApiClient(this._dio);

  final Dio _dio;

  Future<T> get<T>(
    String path, {
    required JsonDecoder<T> decode,
    Map<String, dynamic>? query,
    bool authenticated = true,
    CancelToken? cancelToken,
  }) {
    return _send(
      () => _dio.get<Object?>(
        path,
        queryParameters: query,
        options: _options(authenticated),
        cancelToken: cancelToken,
      ),
      decode,
    );
  }

  Future<T> post<T>(
    String path, {
    required JsonDecoder<T> decode,
    Object? body,
    bool authenticated = true,
    CancelToken? cancelToken,
  }) {
    return _send(
      () => _dio.post<Object?>(
        path,
        data: body,
        options: _options(authenticated),
        cancelToken: cancelToken,
      ),
      decode,
    );
  }

  Future<T> put<T>(String path, {required JsonDecoder<T> decode, Object? body}) {
    return _send(() => _dio.put<Object?>(path, data: body), decode);
  }

  Future<T> patch<T>(String path, {required JsonDecoder<T> decode, Object? body}) {
    return _send(() => _dio.patch<Object?>(path, data: body), decode);
  }

  /// For endpoints that answer 204 No Content.
  Future<void> delete(String path) => _send(() => _dio.delete<Object?>(path), (_) {});

  Options _options(bool authenticated) =>
      Options(extra: {AuthInterceptor.skipAuth: !authenticated});

  Future<T> _send<T>(Future<Response<Object?>> Function() request, JsonDecoder<T> decode) async {
    try {
      final response = await request();
      return decode(response.data);
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}
