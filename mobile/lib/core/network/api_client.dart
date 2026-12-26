import 'dart:typed_data';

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

  /// A file download (CSV or PDF): the bytes, with the file name from Content-Disposition.
  Future<DownloadedFile> download(String path, {Map<String, dynamic>? query}) async {
    try {
      final response = await _dio.get<List<int>>(
        path,
        queryParameters: query,
        options: Options(responseType: ResponseType.bytes),
      );
      final disposition = response.headers.value('content-disposition') ?? '';
      final name = RegExp(r'filename="?([^";]+)"?').firstMatch(disposition)?.group(1);
      return DownloadedFile(
        bytes: Uint8List.fromList(response.data ?? const []),
        name: name ?? path.split('/').last,
        mimeType: response.headers.value(Headers.contentTypeHeader) ?? 'application/octet-stream',
      );
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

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

/// A file the backend sent as a download.
class DownloadedFile {
  const DownloadedFile({required this.bytes, required this.name, required this.mimeType});

  final Uint8List bytes;
  final String name;
  final String mimeType;
}
