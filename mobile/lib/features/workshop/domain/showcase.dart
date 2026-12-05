import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart';
import '../../seller/domain/seller_listing.dart';

/// A service the craftsman offers (backend `ServiceOfferOut`). In the app each one is a
/// project category with an optional description and starting price.
@immutable
class ServiceOffer {
  const ServiceOffer({
    required this.title,
    this.categoryId,
    this.description,
    this.basePrice,
    this.isActive = true,
  });

  factory ServiceOffer.fromJson(Json json) => ServiceOffer(
    title: json['title'] as String,
    categoryId: json['category_id'] as int?,
    description: json['description'] as String?,
    basePrice: json['base_price'] as int?,
    isActive: json['is_active'] as bool? ?? true,
  );

  final String title;
  final int? categoryId;
  final String? description;
  final int? basePrice;
  final bool isActive;

  Json toJson() => {
    'title': title,
    'category_id': categoryId,
    'description': description,
    'base_price': basePrice,
    'is_active': isActive,
  };
}

/// A piece of past work on the craftsman's public profile (backend `PortfolioItemOut`).
/// New and edited items wait for an admin before they show.
@immutable
class PortfolioItem {
  const PortfolioItem({
    required this.id,
    required this.title,
    required this.status,
    required this.photos,
    this.description,
    this.categoryId,
    this.categoryName,
    this.rejectionReason,
  });

  factory PortfolioItem.fromJson(Json json) {
    final category = json['category'] as Json?;
    return PortfolioItem(
      id: json['id'] as int,
      title: json['title'] as String,
      description: json['description'] as String?,
      categoryId: category?['id'] as int?,
      categoryName: category?['name'] as String?,
      status: json['status'] as String,
      rejectionReason: json['rejection_reason'] as String?,
      photos: Photo.list(json['images']),
    );
  }

  final int id;
  final String title;
  final String? description;
  final int? categoryId;
  final String? categoryName;

  /// `pending`, `approved` or `rejected`.
  final String status;
  final String? rejectionReason;
  final List<Photo> photos;
}

/// A finished piece the craftsman sells (backend `ProductOut`). Products move through the
/// same review states as material listings.
@immutable
class CraftsmanProduct {
  const CraftsmanProduct({
    required this.id,
    required this.title,
    required this.categoryId,
    required this.categoryName,
    required this.price,
    required this.quantity,
    required this.deliveryAvailable,
    required this.status,
    required this.photos,
    this.description,
    this.lengthMm,
    this.widthMm,
    this.heightMm,
    this.weightKg,
    this.rejectionReason,
    this.missingForSubmit = const [],
    this.actions = const [],
  });

  factory CraftsmanProduct.fromJson(Json json) {
    final category = json['category'] as Json;
    return CraftsmanProduct(
      id: json['id'] as int,
      title: json['title'] as String,
      description: json['description'] as String?,
      categoryId: category['id'] as int,
      categoryName: category['name'] as String,
      price: json['price'] as int,
      quantity: json['quantity'] as int,
      lengthMm: json['length_mm'] as int?,
      widthMm: json['width_mm'] as int?,
      heightMm: json['height_mm'] as int?,
      weightKg: (json['weight_kg'] as num?)?.toDouble(),
      deliveryAvailable: json['delivery_available'] as bool? ?? false,
      status: ListingStatus.parse(json['status'] as String),
      rejectionReason: json['rejection_reason'] as String?,
      photos: Photo.list(json['images']),
      missingForSubmit: List<String>.from(json['missing_for_submit'] as List? ?? const []),
      actions: List<String>.from(json['allowed_actions'] as List? ?? const []),
    );
  }

  final int id;
  final String title;
  final String? description;
  final int categoryId;
  final String categoryName;
  final int price;
  final int quantity;
  final int? lengthMm;
  final int? widthMm;
  final int? heightMm;
  final double? weightKg;
  final bool deliveryAvailable;
  final ListingStatus status;
  final String? rejectionReason;
  final List<Photo> photos;
  final List<String> missingForSubmit;

  /// edit, add_image, submit, archive, mark_sold_out, relist, restock.
  final List<String> actions;

  bool can(String action) => actions.contains(action);
}

/// What the product form sends (backend `ProductIn`). Sizes are whole millimetres.
@immutable
class ProductInput {
  const ProductInput({
    required this.categoryId,
    required this.title,
    required this.price,
    required this.quantity,
    required this.deliveryAvailable,
    this.description,
    this.lengthMm,
    this.widthMm,
    this.heightMm,
    this.weightKg,
  });

  final int categoryId;
  final String title;
  final String? description;
  final int price;
  final int quantity;
  final int? lengthMm;
  final int? widthMm;
  final int? heightMm;
  final double? weightKg;
  final bool deliveryAvailable;

  Json toJson() => {
    'category_id': categoryId,
    'title': title,
    'description': description,
    'price': price,
    'quantity': quantity,
    'length_mm': lengthMm,
    'width_mm': widthMm,
    'height_mm': heightMm,
    'weight_kg': weightKg,
    'delivery_available': deliveryAvailable,
  };
}
