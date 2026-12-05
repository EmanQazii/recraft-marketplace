import '../../purchasing/domain/order.dart';

/// The Figma tabs on "Purchase Requests", as the order statuses they ask for.
enum RequestFilter {
  all([]),
  pending(['placed']),
  responded([
    'fee_revised',
    'confirmed',
    'ready',
    'out_for_delivery',
    'completed',
    'rejected',
    'cancelled',
    'expired',
    'disputed',
    'settled',
  ]);

  const RequestFilter(this.statuses);

  final List<String> statuses;
}

/// An order as the seller sees it: their wording, and what it means for them.
extension SellerOrderStatus on OrderStatus {
  String get sellerLabel => switch (this) {
    OrderStatus.placed => 'Pending',
    OrderStatus.feeRevised => 'Fee sent',
    OrderStatus.confirmed => 'Accepted',
    OrderStatus.ready => 'Ready for pickup',
    OrderStatus.outForDelivery => 'Out for delivery',
    OrderStatus.rejected => 'Rejected',
    _ => label,
  };

  String get sellerExplanation => switch (this) {
    OrderStatus.placed => 'The request is waiting for a response.',
    OrderStatus.feeRevised => 'Waiting for the buyer to accept your new delivery fee.',
    OrderStatus.confirmed => 'You accepted this request. Arrange the handover with the buyer.',
    OrderStatus.ready => 'Waiting for the buyer to collect the items.',
    OrderStatus.outForDelivery => 'The items are on their way to the buyer.',
    OrderStatus.completed => 'The sale is complete.',
    OrderStatus.rejected => 'You declined this request.',
    OrderStatus.cancelled => 'This request was cancelled.',
    OrderStatus.expired => 'Nobody acted in time, so the request expired and the stock returned.',
    OrderStatus.disputed => 'An admin is looking into a problem with this order.',
    OrderStatus.settled => 'The dispute was settled.',
  };
}
