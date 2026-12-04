import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/material.dart';
import '../../explore/domain/product.dart';

enum CartKind { listing, product }

/// One line of "Selected Items": a material listing or a product, with the quantity the
/// buyer wants. Kept on the device; prices are checked again when the request is sent.
@immutable
class CartItem {
  const CartItem({
    required this.kind,
    required this.id,
    required this.title,
    required this.provider,
    required this.unitPrice,
    required this.maxQuantity,
    this.quantity = 1,
    this.city,
    this.photoUrl,
    this.details,
  });

  factory CartItem.fromListing(Listing l, {int quantity = 1}) => CartItem(
    kind: CartKind.listing,
    id: l.id,
    title: l.title,
    provider: l.seller.name,
    city: l.seller.city,
    unitPrice: l.price,
    maxQuantity: l.quantity,
    quantity: quantity,
    photoUrl: l.cover?.thumbUrl,
    details: l.grade.label,
  );

  factory CartItem.fromProduct(Product p, {int quantity = 1}) => CartItem(
    kind: CartKind.product,
    id: p.id,
    title: p.title,
    provider: p.maker.name,
    city: p.maker.city,
    unitPrice: p.price,
    maxQuantity: p.quantity,
    quantity: quantity,
    photoUrl: p.cover?.thumbUrl,
    details: p.category.name,
  );

  factory CartItem.fromJson(Map<String, dynamic> json) => CartItem(
    kind: CartKind.values.byName(json['kind'] as String),
    id: json['id'] as int,
    title: json['title'] as String,
    provider: json['provider'] as String,
    city: json['city'] as String?,
    unitPrice: json['unit_price'] as int,
    maxQuantity: json['max_quantity'] as int,
    quantity: json['quantity'] as int,
    photoUrl: json['photo_url'] as String?,
    details: json['details'] as String?,
  );

  final CartKind kind;
  final int id;
  final String title;

  /// Seller business name or maker name.
  final String provider;
  final String? city;
  final int unitPrice;
  final int maxQuantity;
  final int quantity;
  final String? photoUrl;

  /// Condition (materials) or category (products).
  final String? details;

  String get key => '${kind.name}:$id';
  int get subtotal => unitPrice * quantity;

  CartItem copyWith({int? quantity, int? unitPrice}) => CartItem(
    kind: kind,
    id: id,
    title: title,
    provider: provider,
    city: city,
    unitPrice: unitPrice ?? this.unitPrice,
    maxQuantity: maxQuantity,
    quantity: quantity ?? this.quantity,
    photoUrl: photoUrl,
    details: details,
  );

  Map<String, Object?> toJson() => {
    'kind': kind.name,
    'id': id,
    'title': title,
    'provider': provider,
    'city': city,
    'unit_price': unitPrice,
    'max_quantity': maxQuantity,
    'quantity': quantity,
    'photo_url': photoUrl,
    'details': details,
  };
}
