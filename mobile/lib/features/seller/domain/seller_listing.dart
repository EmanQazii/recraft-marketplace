import 'package:flutter/material.dart';

import '../../../core/widgets/feedback/status_badge.dart';
import '../../explore/domain/common.dart';

/// A listing's place in review and sale (backend `ListingStatus`).
enum ListingStatus {
  draft('draft', 'Draft', StatusTone.neutral, Icons.edit_note_rounded),
  pendingReview('pending_review', 'Pending Review', StatusTone.waiting, Icons.schedule_rounded),
  active('active', 'Active', StatusTone.positive, Icons.check_circle_outline_rounded),
  rejected('rejected', 'Rejected', StatusTone.attention, Icons.cancel_outlined),
  soldOut('sold_out', 'Sold', StatusTone.neutral, Icons.sell_outlined),
  archived('archived', 'Inactive', StatusTone.neutral, Icons.block_outlined);

  const ListingStatus(this.api, this.label, this.tone, this.icon);

  final String api;
  final String label;
  final StatusTone tone;
  final IconData icon;

  static ListingStatus parse(String value) =>
      values.firstWhere((s) => s.api == value, orElse: () => draft);
}

/// The Figma tabs on "My Material Listings", as the status they ask the backend for.
enum ListingFilter {
  all(null),
  active(ListingStatus.active),
  sold(ListingStatus.soldOut),
  inactive(ListingStatus.archived);

  const ListingFilter(this.status);

  final ListingStatus? status;
}

/// Units the seller may measure the length and width in (backend `SizeUnit`).
enum SizeUnit {
  inch('in', 'in'),
  foot('ft', 'ft'),
  cm('cm', 'cm'),
  mm('mm', 'mm');

  const SizeUnit(this.api, this.label);

  final String api;
  final String label;

  /// Thickness takes millimetres or inches only.
  String get thicknessApi => this == inch || this == foot ? 'in' : 'mm';

  /// Millimetres in one of this unit.
  double get millimetres => switch (this) {
    inch => 25.4,
    foot => 304.8,
    cm => 10,
    mm => 1,
  };
}

/// The seller's own listing, in any status (backend `ListingOut`).
@immutable
class SellerListing {
  const SellerListing({
    required this.id,
    required this.title,
    required this.materialTypeId,
    required this.materialTypeName,
    required this.lengthMm,
    required this.widthMm,
    required this.thicknessMm,
    required this.quantity,
    required this.grade,
    required this.price,
    required this.deliveryAvailable,
    required this.status,
    required this.photos,
    this.description,
    this.colour,
    this.finish,
    this.rejectionReason,
    this.missingForSubmit = const [],
    this.actions = const [],
  });

  factory SellerListing.fromJson(Json json) {
    final type = json['material_type'] as Json;
    return SellerListing(
      id: json['id'] as int,
      title: json['title'] as String,
      description: json['description'] as String?,
      materialTypeId: type['id'] as int,
      materialTypeName: type['name'] as String,
      lengthMm: json['length_mm'] as int,
      widthMm: json['width_mm'] as int,
      thicknessMm: json['thickness_mm'] as int,
      quantity: json['quantity'] as int,
      grade: Grade.parse(json['grade'] as String),
      colour: json['colour'] as String?,
      finish: json['finish'] as String?,
      price: json['price'] as int,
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
  final int materialTypeId;
  final String materialTypeName;
  final int lengthMm;
  final int widthMm;
  final int thicknessMm;
  final int quantity;
  final Grade grade;
  final String? colour;
  final String? finish;

  /// Rupees per piece.
  final int price;
  final bool deliveryAvailable;
  final ListingStatus status;
  final String? rejectionReason;
  final List<Photo> photos;

  /// What must be added before it can be submitted ("photo", "seller_location").
  final List<String> missingForSubmit;

  /// What the seller may do now: edit, add_image, submit, archive, mark_sold_out, relist.
  final List<String> actions;

  bool can(String action) => actions.contains(action);

  String? get coverUrl => photos.isEmpty ? null : photos.first.thumbUrl;
}

/// What the listing form sends (backend `ListingIn`). Sizes go as typed, in [unit]; the
/// server converts them to millimetres.
@immutable
class ListingInput {
  const ListingInput({
    required this.materialTypeId,
    required this.title,
    required this.length,
    required this.width,
    required this.thickness,
    required this.unit,
    required this.quantity,
    required this.grade,
    required this.price,
    required this.deliveryAvailable,
    this.description,
    this.colour,
    this.finish,
  });

  final int materialTypeId;
  final String title;
  final String? description;
  final double length;
  final double width;
  final double thickness;
  final SizeUnit unit;
  final int quantity;
  final Grade grade;
  final String? colour;
  final String? finish;
  final int price;
  final bool deliveryAvailable;

  Json toJson() => {
    'material_type_id': materialTypeId,
    'title': title,
    'description': description,
    'length': length,
    'width': width,
    'thickness': thickness,
    'size_unit': unit.api,
    'thickness_unit': unit.thicknessApi,
    'quantity': quantity,
    'grade': grade.code,
    'colour': colour,
    'finish': finish,
    'price': price,
    'delivery_available': deliveryAvailable,
  };
}
