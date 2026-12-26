import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart' show Json;

/// How the buyer receives the items (backend C25).
enum DeliveryMethod {
  pickup('pickup', 'Self-pickup'),
  sellerDelivery('seller_delivery', 'Seller delivery'),
  platformArranged('platform_arranged', 'ReCraft transport');

  const DeliveryMethod(this.api, this.label);

  final String api;
  final String label;

  static DeliveryMethod parse(String value) =>
      values.firstWhere((m) => m.api == value, orElse: () => pickup);
}

/// Order status (backend ORDER_STATUS), with what it means for the buyer.
enum OrderStatus {
  placed('Pending', 'Waiting for the seller to review your request.'),
  feeRevised('New delivery fee', 'The seller changed the delivery fee. Accept it or cancel.'),
  confirmed('Confirmed', 'The seller accepted your request. Arrange the handover in Chat.'),
  ready('Ready', 'Your items are ready for pickup or delivery.'),
  outForDelivery('On the way', 'Your items are out for delivery.'),
  completed('Completed', 'The order is complete.'),
  rejected('Declined', 'The seller could not accept this request.'),
  cancelled('Cancelled', 'This request was cancelled.'),
  expired('Expired', 'Nobody acted in time, so the request expired and the stock was released.'),
  disputed('In dispute', 'An admin is looking into a problem with this order.'),
  settled('Settled', 'The dispute was settled.');

  const OrderStatus(this.label, this.explanation);

  final String label;
  final String explanation;

  static OrderStatus parse(String value) => switch (value) {
    'fee_revised' => feeRevised,
    'out_for_delivery' => outForDelivery,
    _ => values.firstWhere((s) => s.name == value, orElse: () => placed),
  };

  bool get isOpen =>
      const {placed, feeRevised, confirmed, ready, outForDelivery, disputed}.contains(this);
  bool get isClosedBadly => const {rejected, cancelled, expired}.contains(this);
}

@immutable
class OrderItem {
  const OrderItem({
    required this.title,
    required this.quantity,
    required this.unitPrice,
    required this.lineTotal,
    this.listingId,
    this.productId,
    this.photoUrl,
    this.thumbUrl,
  });

  factory OrderItem.fromJson(Json json) => OrderItem(
    title: json['title'] as String,
    quantity: json['quantity'] as int,
    unitPrice: json['unit_price'] as int,
    lineTotal: json['line_total'] as int,
    listingId: json['listing_id'] as int?,
    productId: json['product_id'] as int?,
    photoUrl: (json['photo'] as Json?)?['url'] as String?,
    thumbUrl: (json['photo'] as Json?)?['thumb_url'] as String?,
  );

  final String title;
  final int quantity;
  final int unitPrice;
  final int lineTotal;
  final int? listingId;
  final int? productId;

  /// The listing's or product's cover photo, if it has one.
  final String? photoUrl;
  final String? thumbUrl;
}

@immutable
class OrderEvent {
  const OrderEvent({required this.status, required this.at, this.note});

  factory OrderEvent.fromJson(Json json) => OrderEvent(
    status: OrderStatus.parse(json['to_status'] as String),
    at: DateTime.parse(json['created_at'] as String),
    note: json['note'] as String?,
  );

  final OrderStatus status;
  final DateTime at;
  final String? note;
}

/// A purchase request as the backend tracks it (`OrderOut`).
@immutable
class Order {
  const Order({
    required this.id,
    required this.status,
    required this.providerName,
    required this.deliveryMethod,
    required this.deliveryFee,
    required this.itemsTotal,
    required this.total,
    required this.items,
    required this.createdAt,
    required this.contactName,
    this.providerKind = 'seller',
    this.providerCity,
    this.history = const [],
    this.actions = const [],
    this.contactPhone,
    this.contactNote,
    this.shipToAddress,
    this.buyerNote,
    this.cancelReason,
    this.expiresAt,
  });

  factory Order.fromJson(Json json) {
    final provider = json['provider'] as Json;
    final contact = json['contact'] as Json? ?? const {};
    return Order(
      id: json['id'] as int,
      status: OrderStatus.parse(json['status'] as String),
      providerKind: provider['kind'] as String,
      providerName: provider['name'] as String,
      providerCity: provider['city'] as String?,
      deliveryMethod: DeliveryMethod.parse(json['delivery_method'] as String),
      deliveryFee: json['delivery_fee'] as int,
      itemsTotal: json['items_total'] as int,
      total: json['total'] as int,
      items: [for (final i in json['items'] as List) OrderItem.fromJson(i as Json)],
      history: [
        for (final h in json['history'] as List? ?? const []) OrderEvent.fromJson(h as Json),
      ],
      actions: List<String>.from(json['actions'] as List? ?? const []),
      createdAt: DateTime.parse(json['created_at'] as String),
      contactName: contact['name'] as String? ?? provider['name'] as String,
      contactPhone: contact['phone'] as String?,
      contactNote: contact['note'] as String?,
      shipToAddress: json['ship_to_address'] as String?,
      buyerNote: json['buyer_note'] as String?,
      cancelReason: json['cancel_reason'] as String?,
      expiresAt: DateTime.tryParse(json['expires_at'] as String? ?? ''),
    );
  }

  final int id;
  final OrderStatus status;

  /// `seller` for materials, `craftsman` for products.
  final String providerKind;
  final String providerName;
  final String? providerCity;
  final DeliveryMethod deliveryMethod;
  final int deliveryFee;
  final int itemsTotal;
  final int total;
  final List<OrderItem> items;
  final List<OrderEvent> history;

  /// What the buyer may do next (`cancel`, `accept_fee`, `decline_fee`, `dispute`).
  final List<String> actions;
  final DateTime createdAt;
  final String contactName;

  /// Null until the order is confirmed (backend D4).
  final String? contactPhone;
  final String? contactNote;
  final String? shipToAddress;
  final String? buyerNote;
  final String? cancelReason;
  final DateTime? expiresAt;

  /// "RC-1048", as in Figma.
  String get reference => 'RC-$id';

  bool can(String action) => actions.contains(action);
}

/// One way of receiving an item, from `GET /delivery/estimate`.
@immutable
class DeliveryOption {
  const DeliveryOption({
    required this.method,
    required this.available,
    required this.reason,
    this.fee,
  });

  factory DeliveryOption.fromJson(Json json) => DeliveryOption(
    method: DeliveryMethod.parse(json['method'] as String),
    available: json['available'] as bool,
    fee: json['fee'] as int?,
    reason: json['reason'] as String,
  );

  final DeliveryMethod method;
  final bool available;
  final int? fee;
  final String reason;
}
