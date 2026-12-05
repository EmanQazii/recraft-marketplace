import 'package:flutter/foundation.dart';

/// The Activity chip a notification belongs to (`chip` in the API).
enum NotificationChip {
  buying,
  selling,
  crafting,
  general;

  static NotificationChip? parse(Object? value) =>
      NotificationChip.values.where((c) => c.name == value).firstOrNull;
}

/// One in-app notification (`NotificationOut`).
@immutable
class AppNotification {
  const AppNotification({
    required this.id,
    required this.type,
    required this.chip,
    required this.title,
    required this.createdAt,
    this.body,
    this.payload = const {},
    this.readAt,
  });

  factory AppNotification.fromJson(Map<String, dynamic> json) => AppNotification(
    id: json['id'] as int,
    type: json['type'] as String,
    chip: NotificationChip.parse(json['chip']) ?? NotificationChip.general,
    title: json['title'] as String,
    body: json['body'] as String?,
    payload: (json['payload'] as Map?)?.cast<String, Object?>() ?? const {},
    readAt: DateTime.tryParse(json['read_at'] as String? ?? ''),
    createdAt: DateTime.parse(json['created_at'] as String),
  );

  final int id;

  /// What happened, e.g. `order.confirmed`, `quote.received`, `listing.reject`.
  final String type;
  final NotificationChip chip;
  final String title;
  final String? body;

  /// Ids of what to open: `order_id`, `job_id`, `request_id`, `listing_id`, ...
  final Map<String, Object?> payload;
  final DateTime? readAt;
  final DateTime createdAt;

  bool get unread => readAt == null;

  /// The thing it is about: `order`, `job`, `request`, `quote`, `listing`, `product`,
  /// `portfolio_item`, `profile`, `review` or `report`.
  String get subject => type.split('.').first;

  /// What happened to it: `confirmed`, `reject`, `received`, ...
  String get event => type.split('.').last;

  /// An admin turned the item or profile down; [body] holds the reason.
  bool get isRejection =>
      event == 'reject' &&
      const {'listing', 'product', 'portfolio_item', 'profile'}.contains(subject);

  int? idOf(String key) => (payload[key] as num?)?.toInt();

  AppNotification markedRead(DateTime at) => AppNotification(
    id: id,
    type: type,
    chip: chip,
    title: title,
    body: body,
    payload: payload,
    readAt: readAt ?? at,
    createdAt: createdAt,
  );
}

/// One page of `GET /notifications`.
class NotificationPage {
  const NotificationPage(this.items, this.total);

  final List<AppNotification> items;
  final int total;
}
