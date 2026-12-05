import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../domain/conversation.dart';

/// `/conversations`: threads and their messages.
class ChatRepository {
  ChatRepository(this._api);

  final ApiClient _api;

  static const pageSize = 50;

  static Conversation _conversation(Object? json) =>
      Conversation.fromJson(json! as Map<String, dynamic>);

  static List<ChatMessage> _messages(Object? json) => [
    for (final m in json! as List) ChatMessage.fromJson(m as Map<String, dynamic>),
  ];

  /// Opens the thread about one item, or returns the one that exists. A customer opening
  /// a request thread names the invited craftsman.
  Future<Conversation> open(ChatContext context, int id, {int? craftsmanId}) => _api.post(
    '/conversations',
    body: {'context_type': context.name, 'context_id': id, 'craftsman_id': ?craftsmanId},
    decode: _conversation,
  );

  /// Most recent activity first.
  Future<List<Conversation>> conversations() => _api.get(
    '/conversations',
    query: {'limit': 100},
    decode: (json) => [
      for (final c in (json! as Map<String, dynamic>)['items'] as List) _conversation(c),
    ],
  );

  Future<Conversation> conversation(int id) =>
      _api.get('/conversations/$id', decode: _conversation);

  /// Oldest first: the newest [pageSize] (before [before] when scrolling back), or
  /// everything after [after] when polling.
  Future<List<ChatMessage>> messages(int id, {int? after, int? before}) => _api.get(
    '/conversations/$id/messages',
    query: {'after': ?after, 'before': ?before, 'limit': pageSize},
    decode: _messages,
  );

  Future<ChatMessage> send(int id, String body) => _api.post(
    '/conversations/$id/messages',
    body: {'body': body},
    decode: (json) => ChatMessage.fromJson(json! as Map<String, dynamic>),
  );

  Future<void> markRead(int id) => _api.post<void>('/conversations/$id/read', decode: (_) {});
}

final chatRepositoryProvider = Provider<ChatRepository>(
  (ref) => ChatRepository(ref.watch(apiClientProvider)),
);
