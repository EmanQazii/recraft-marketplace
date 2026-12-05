import 'package:flutter/foundation.dart';

/// What a thread is about (`context_type`).
enum ChatContext {
  order,
  job,
  listing,
  request,
  product;

  static ChatContext parse(Object? value) =>
      ChatContext.values.where((c) => c.name == value).firstOrNull ?? ChatContext.listing;
}

/// The other person's side of the item: the seller or craftsman behind it, or the buyer.
enum ChatRole {
  buyer,
  seller,
  craftsman;

  static ChatRole parse(Object? value) =>
      ChatRole.values.where((r) => r.name == value).firstOrNull ?? ChatRole.buyer;
}

/// One message (`MessageOut`). Phone numbers arrive masked until an order is confirmed or a
/// quote accepted between the two.
@immutable
class ChatMessage {
  const ChatMessage({
    required this.id,
    required this.mine,
    required this.body,
    required this.createdAt,
    this.readAt,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) => ChatMessage(
    id: json['id'] as int,
    mine: json['mine'] as bool? ?? false,
    body: json['body'] as String,
    readAt: DateTime.tryParse(json['read_at'] as String? ?? ''),
    createdAt: DateTime.parse(json['created_at'] as String),
  );

  final int id;
  final bool mine;
  final String body;

  /// When the other participant read it.
  final DateTime? readAt;
  final DateTime createdAt;
}

/// A thread with one other person about one item (`ConversationOut`).
@immutable
class Conversation {
  const Conversation({
    required this.id,
    required this.context,
    required this.contextId,
    required this.label,
    required this.otherName,
    required this.otherRole,
    this.lastMessage,
    this.lastMessageAt,
    this.unread = 0,
    this.phoneNote,
  });

  factory Conversation.fromJson(Map<String, dynamic> json) {
    final other = json['other'] as Map<String, dynamic>;
    final last = json['last_message'] as Map<String, dynamic>?;
    return Conversation(
      id: json['id'] as int,
      context: ChatContext.parse(json['context_type']),
      contextId: json['context_id'] as int,
      label: json['context_label'] as String,
      otherName: other['name'] as String,
      otherRole: ChatRole.parse(other['role']),
      lastMessage: last == null ? null : ChatMessage.fromJson(last),
      lastMessageAt: DateTime.tryParse(json['last_message_at'] as String? ?? ''),
      unread: (json['unread'] as num?)?.toInt() ?? 0,
      phoneNote: json['phone_note'] as String?,
    );
  }

  final int id;
  final ChatContext context;
  final int contextId;

  /// "Order #12", the listing title, "Job #4: Bench".
  final String label;
  final String otherName;
  final ChatRole otherRole;
  final ChatMessage? lastMessage;
  final DateTime? lastMessageAt;
  final int unread;

  /// Why phone numbers are hidden, while they are.
  final String? phoneNote;

  /// The user sells or crafts the item: the other side is the buyer.
  bool get iAmProvider => otherRole == ChatRole.buyer;
}
