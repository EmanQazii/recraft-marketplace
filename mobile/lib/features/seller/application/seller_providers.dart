import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../purchasing/domain/order.dart';
import '../data/seller_repository.dart';
import '../domain/seller_listing.dart';
import '../domain/seller_order.dart';
import '../domain/seller_profile.dart';

final sellerProfileProvider = FutureProvider.autoDispose<SellerProfile>(
  (ref) => ref.watch(sellerRepositoryProvider).profile(),
);

final sellerStatsProvider = FutureProvider.autoDispose<SellerStats?>(
  (ref) => ref.watch(sellerRepositoryProvider).stats(),
);

/// The seller's listings for one Figma tab, newest first.
final sellerListingsProvider = FutureProvider.autoDispose
    .family<List<SellerListing>, ListingFilter>(
      (ref, filter) => ref.watch(sellerRepositoryProvider).listings(status: filter.status),
    );

final sellerListingProvider = FutureProvider.autoDispose.family<SellerListing, int>(
  (ref, id) => ref.watch(sellerRepositoryProvider).listing(id),
);

/// Purchase requests to the seller for one Figma tab, newest first.
final sellerRequestsProvider = FutureProvider.autoDispose.family<List<Order>, RequestFilter>(
  (ref, filter) => ref.watch(sellerRepositoryProvider).requests(filter: filter),
);

extension SellerRefresh on WidgetRef {
  /// Refreshes everything a listing change can affect.
  void refreshListings() => this
    ..invalidate(sellerListingsProvider)
    ..invalidate(sellerListingProvider)
    ..invalidate(sellerStatsProvider);

  /// Refreshes everything an answer to a purchase request can affect.
  void refreshRequests() => this
    ..invalidate(sellerRequestsProvider)
    ..invalidate(sellerStatsProvider);
}
