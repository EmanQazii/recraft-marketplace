import 'package:flutter/foundation.dart';

/// What can be saved (`item_type`). Templates are the project ideas.
enum SavedType {
  listing,
  product,
  template,
  craftsman;

  static SavedType? parse(Object? value) =>
      SavedType.values.where((t) => t.name == value).firstOrNull;
}

/// One saved item with enough to draw its card (`SavedItemOut`).
@immutable
class SavedItem {
  const SavedItem({
    required this.type,
    required this.id,
    required this.savedAt,
    required this.available,
    this.title,
    this.subtitle,
    this.price,
    this.imageUrl,
    this.slug,
  });

  factory SavedItem.fromJson(Map<String, dynamic> json) => SavedItem(
    type: SavedType.parse(json['item_type']) ?? SavedType.listing,
    id: json['item_id'] as int,
    savedAt: DateTime.parse(json['saved_at'] as String),
    available: json['available'] as bool? ?? false,
    title: json['title'] as String?,
    subtitle: json['subtitle'] as String?,
    price: (json['price'] as num?)?.toInt(),
    imageUrl: json['image_url'] as String?,
    slug: json['slug'] as String?,
  );

  final SavedType type;
  final int id;
  final DateTime savedAt;

  /// Public and, for materials and products, in stock.
  final bool available;

  /// Null when the item was deleted after it was saved.
  final String? title;

  /// The seller, craftsman, category or city.
  final String? subtitle;

  /// Rupees, for materials and products.
  final int? price;
  final String? imageUrl;

  /// Project ideas only: their page is `/projects/{slug}`.
  final String? slug;

  bool get exists => title != null;

  /// The `type:id` key the hearts use.
  String get key => '${type.name}:$id';
}
