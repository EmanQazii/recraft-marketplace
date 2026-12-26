/// Notifications, saved items and chat as the API returns them.
library;

/// [minutesAgo] before now, as the API sends it (UTC ISO 8601).
String ago(int minutesAgo) =>
    DateTime.now().toUtc().subtract(Duration(minutes: minutesAgo)).toIso8601String();

/// A moment earlier today in local time, whatever the time of day the tests run: five
/// minutes ago, or half-way back to midnight in the first ten minutes of the day.
String earlierToday() {
  final now = DateTime.now();
  final sinceMidnight = now.difference(DateTime(now.year, now.month, now.day));
  final back = sinceMidnight < const Duration(minutes: 10)
      ? sinceMidnight ~/ 2
      : const Duration(minutes: 5);
  return now.subtract(back).toUtc().toIso8601String();
}

/// Noon yesterday in local time: always the "Yesterday" group, even just after midnight.
String yesterdayNoon() {
  final now = DateTime.now();
  return DateTime(now.year, now.month, now.day - 1, 12).toUtc().toIso8601String();
}

Map<String, Object?> notification(
  int id, {
  required String type,
  required String title,
  String chip = 'buying',
  String? body,
  Map<String, Object?> payload = const {},
  bool read = false,
  String? createdAt,
}) => {
  'id': id,
  'type': type,
  'chip': chip,
  'title': title,
  'body': body,
  'payload': payload,
  'read_at': read ? ago(1) : null,
  'created_at': createdAt ?? earlierToday(),
};

final notifications = [
  notification(
    1,
    type: 'order.confirmed',
    title: 'Order #501 was confirmed',
    body: 'See you at pickup.',
    payload: {'order_id': 501},
  ),
  notification(
    2,
    type: 'listing.reject',
    chip: 'selling',
    title: 'Listing not approved: Hardwood Boards',
    body: 'Add a clear photo of the full item.',
    payload: {'listing_id': 12},
    createdAt: yesterdayNoon(),
  ),
];

Map<String, Object?> page(List<Object?> items) => {
  'items': items,
  'total': items.length,
  'limit': 50,
  'offset': 0,
};

final savedItems = [
  {
    'item_type': 'listing',
    'item_id': 1,
    'saved_at': ago(10),
    'available': true,
    'title': 'Fir Wood Offcuts',
    'subtitle': 'Multan Timber Yard',
    'price': 180,
    'image_url': null,
    'slug': null,
  },
  {
    'item_type': 'template',
    'item_id': 4,
    'saved_at': ago(20),
    'available': true,
    'title': 'Reclaimed Wood Bench',
    'subtitle': 'Seating',
    'price': null,
    'image_url': null,
    'slug': 'reclaimed-wood-bench',
  },
];

Map<String, Object?> message(int id, String body, {bool mine = false, int minutesAgo = 30}) => {
  'id': id,
  'conversation_id': 40,
  'sender_id': mine ? 7 : 3,
  'mine': mine,
  'body': body,
  'read_at': null,
  'created_at': ago(minutesAgo),
};

Map<String, Object?> conversation({int unread = 1, Map<String, Object?>? last}) => {
  'id': 40,
  'context_type': 'listing',
  'context_id': 1,
  'context_label': 'Fir Wood Offcuts',
  'other': {'user_id': 3, 'name': 'Farah Khan', 'role': 'seller'},
  'last_message': last ?? message(2, 'Your offcuts are ready for collection.'),
  'last_message_at': ago(30),
  'unread': unread,
  'phone_visible': false,
  'phone_note': 'Phone numbers are hidden until an order is confirmed.',
  'created_at': ago(90),
};
