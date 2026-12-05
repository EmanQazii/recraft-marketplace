import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../../shell/application/badges_provider.dart';
import '../data/chat_repository.dart';
import '../domain/conversation.dart';

/// The Chat tab's threads, most recent first, refreshed every [interval] (D5) while shown.
class ConversationsController extends AsyncNotifier<List<Conversation>> {
  static const interval = Duration(seconds: 30);

  @override
  Future<List<Conversation>> build() async {
    ref.watch(sessionProvider.select((s) => s.value?.id));
    final timer = Timer.periodic(interval, (_) => refresh());
    ref.onDispose(timer.cancel);
    return ref.watch(chatRepositoryProvider).conversations();
  }

  /// Reloads quietly; a failure keeps the list shown.
  Future<void> refresh() async {
    try {
      final list = await ref.read(chatRepositoryProvider).conversations();
      if (ref.mounted) state = AsyncData(list);
    } on Object {
      // Keep the previous list.
    }
  }
}

final conversationsProvider =
    AsyncNotifierProvider.autoDispose<ConversationsController, List<Conversation>>(
      ConversationsController.new,
    );

/// One thread's header: the other person and the item.
final conversationProvider = FutureProvider.autoDispose.family<Conversation, int>(
  (ref, id) => ref.watch(chatRepositoryProvider).conversation(id),
);

/// A message typed here that the server has not stored yet.
@immutable
class PendingMessage {
  const PendingMessage(this.localId, this.body, {this.failed = false});

  final int localId;
  final String body;
  final bool failed;
}

@immutable
class ThreadState {
  const ThreadState({
    required this.messages,
    this.hasOlder = false,
    this.loadingOlder = false,
    this.pending = const [],
  });

  /// Oldest first.
  final List<ChatMessage> messages;
  final bool hasOlder;
  final bool loadingOlder;
  final List<PendingMessage> pending;

  ThreadState copyWith({
    List<ChatMessage>? messages,
    bool? hasOlder,
    bool? loadingOlder,
    List<PendingMessage>? pending,
  }) => ThreadState(
    messages: messages ?? this.messages,
    hasOlder: hasOlder ?? this.hasOlder,
    loadingOlder: loadingOlder ?? this.loadingOlder,
    pending: pending ?? this.pending,
  );
}

/// The messages of one open thread. Polls for new ones every [poll] while the thread is
/// on screen and marks the other person's messages read as they arrive.
class ThreadController extends AsyncNotifier<ThreadState> {
  ThreadController(this.conversationId);

  final int conversationId;

  static const poll = Duration(seconds: 5);

  ChatRepository get _repository => ref.read(chatRepositoryProvider);
  var _nextLocalId = 0;
  var _polling = false;

  @override
  Future<ThreadState> build() async {
    final messages = await ref.watch(chatRepositoryProvider).messages(conversationId);
    final timer = Timer.periodic(poll, (_) => _poll());
    ref.onDispose(timer.cancel);
    unawaited(_markRead(messages));
    return ThreadState(messages: messages, hasOlder: messages.length >= ChatRepository.pageSize);
  }

  Future<void> _poll() async {
    final current = state.value;
    if (current == null || _polling) return;
    _polling = true;
    try {
      final after = current.messages.isEmpty ? null : current.messages.last.id;
      final fresh = after == null
          ? await _repository.messages(conversationId)
          : await _repository.messages(conversationId, after: after);
      if (!ref.mounted || fresh.isEmpty) return;
      _append(fresh);
      await _markRead(fresh);
    } on Object {
      // Try again on the next tick.
    } finally {
      _polling = false;
    }
  }

  Future<void> loadOlder() async {
    final current = state.value;
    if (current == null || !current.hasOlder || current.loadingOlder) return;
    state = AsyncData(current.copyWith(loadingOlder: true));
    try {
      final older = await _repository.messages(conversationId, before: current.messages.first.id);
      if (!ref.mounted) return;
      final latest = state.value ?? current;
      state = AsyncData(
        latest.copyWith(
          messages: [...older, ...latest.messages],
          hasOlder: older.length >= ChatRepository.pageSize,
          loadingOlder: false,
        ),
      );
    } on Object {
      if (ref.mounted) state = AsyncData((state.value ?? current).copyWith(loadingOlder: false));
    }
  }

  /// Shows [body] at once as pending, then as sent once the server stores it.
  Future<void> send(String body) async {
    final text = body.trim();
    if (text.isEmpty) return;
    final pending = PendingMessage(_nextLocalId++, text);
    _setPending((list) => [...list, pending]);
    await _deliver(pending);
  }

  /// Sends a failed message again.
  Future<void> retry(PendingMessage message) async {
    final again = PendingMessage(message.localId, message.body);
    _setPending((list) => [for (final p in list) p.localId == message.localId ? again : p]);
    await _deliver(again);
  }

  Future<void> _deliver(PendingMessage pending) async {
    try {
      final sent = await _repository.send(conversationId, pending.body);
      if (!ref.mounted) return;
      _setPending((list) => list.where((p) => p.localId != pending.localId).toList());
      _append([sent]);
      if (ref.exists(conversationsProvider)) {
        unawaited(ref.read(conversationsProvider.notifier).refresh());
      }
    } on Object {
      if (!ref.mounted) return;
      final failed = PendingMessage(pending.localId, pending.body, failed: true);
      _setPending((list) => [for (final p in list) p.localId == pending.localId ? failed : p]);
    }
  }

  void _append(List<ChatMessage> fresh) {
    final current = state.value;
    if (current == null) return;
    final known = current.messages.map((m) => m.id).toSet();
    final added = fresh.where((m) => !known.contains(m.id)).toList();
    if (added.isEmpty) return;
    state = AsyncData(current.copyWith(messages: [...current.messages, ...added]));
  }

  void _setPending(List<PendingMessage> Function(List<PendingMessage>) change) {
    final current = state.value;
    if (current == null) return;
    state = AsyncData(current.copyWith(pending: change(current.pending)));
  }

  Future<void> _markRead(List<ChatMessage> messages) async {
    if (!messages.any((m) => !m.mine && m.readAt == null)) return;
    try {
      await _repository.markRead(conversationId);
      if (!ref.mounted) return;
      await ref.read(badgesProvider.notifier).refresh();
      if (ref.exists(conversationsProvider)) {
        await ref.read(conversationsProvider.notifier).refresh();
      }
    } on Object {
      // The badge catches up on its own poll.
    }
  }
}

final threadProvider = AsyncNotifierProvider.autoDispose.family<ThreadController, ThreadState, int>(
  ThreadController.new,
);
