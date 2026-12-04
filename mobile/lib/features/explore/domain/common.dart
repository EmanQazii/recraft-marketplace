import 'package:flutter/foundation.dart' show immutable;

typedef Json = Map<String, dynamic>;

/// A photo (backend `ImageOut`).
@immutable
class Photo {
  const Photo({required this.id, required this.url, required this.thumbUrl});

  factory Photo.fromJson(Json json) => Photo(
    id: json['id'] as int,
    url: json['url'] as String,
    thumbUrl: json['thumb_url'] as String,
  );

  static Photo? maybe(Object? json) => json == null ? null : Photo.fromJson(json as Json);

  static List<Photo> list(Object? json) => [
    for (final item in (json as List? ?? const [])) Photo.fromJson(item as Json),
  ];

  final int id;
  final String url;
  final String thumbUrl;
}

/// A project category, also used as a product category and a craftsman skill
/// (backend `TemplateCategoryOut`).
@immutable
class Category {
  const Category({required this.id, required this.slug, required this.name});

  factory Category.fromJson(Json json) =>
      Category(id: json['id'] as int, slug: json['slug'] as String, name: json['name'] as String);

  final int id;
  final String slug;
  final String name;

  @override
  bool operator ==(Object other) => other is Category && other.id == id;

  @override
  int get hashCode => id.hashCode;
}

/// One page of search results.
@immutable
class ResultPage<T> {
  const ResultPage({
    required this.items,
    required this.total,
    required this.offset,
    this.distanceNote,
  });

  factory ResultPage.fromJson(Json json, T Function(Json) item) => ResultPage(
    items: [for (final i in json['items'] as List) item(i as Json)],
    total: json['total'] as int,
    offset: json['offset'] as int,
    distanceNote: json['distance_note'] as String?,
  );

  final List<T> items;
  final int total;
  final int offset;

  /// "Straight-line distance…" when distances are shown.
  final String? distanceNote;
}

/// Material condition (backend grade A, B, C; E13).
enum Grade {
  a('A', 'Like new'),
  b('B', 'Good'),
  c('C', 'Used');

  const Grade(this.code, this.label);

  final String code;
  final String label;

  static Grade parse(String code) => values.firstWhere((g) => g.code == code, orElse: () => b);
}
