import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../domain/insights.dart';

/// Insights and statements for the signed-in seller or craftsman.
class InsightsRepository {
  InsightsRepository(this._api);

  final ApiClient _api;

  Future<Insights> load(InsightsRole role, InsightsRange range, {DateTime? now}) => _api.get(
    role.path,
    query: range.query(now ?? DateTime.now()),
    decode: (json) => Insights.fromJson(json! as Json),
  );

  /// `format` is `pdf` or `csv`.
  Future<DownloadedFile> statement(
    InsightsRole role,
    InsightsRange range,
    String format, {
    DateTime? now,
  }) => _api.download(
    '${role.path}/statement',
    query: {...range.query(now ?? DateTime.now()), 'format': format},
  );
}

final insightsRepositoryProvider = Provider<InsightsRepository>(
  (ref) => InsightsRepository(ref.watch(apiClientProvider)),
);

/// Hands a downloaded statement to the phone's share sheet (save to Files, WhatsApp, email).
/// Tests replace it, as the share sheet is a platform screen.
typedef ShareFile = Future<void> Function(DownloadedFile file);

final shareFileProvider = Provider<ShareFile>(
  (ref) => (file) async {
    await SharePlus.instance.share(
      ShareParams(
        files: [XFile.fromData(file.bytes, mimeType: file.mimeType, name: file.name)],
        fileNameOverrides: [file.name],
        subject: file.name,
      ),
    );
  },
);
