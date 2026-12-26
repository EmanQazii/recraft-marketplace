import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../data/reviews_repository.dart';
import '../domain/review.dart';

/// What the signed-in user can still review. Invalidated after a review is posted or an
/// order is marked received.
final toReviewProvider = FutureProvider<List<ToReview>>((ref) async {
  final userId = ref.watch(sessionProvider.select((s) => s.value?.id));
  if (userId == null) return const [];
  return ref.watch(reviewsRepositoryProvider).toWrite();
});

/// The review prompt for one order, if it is still waiting for a review.
final orderToReviewProvider = Provider.autoDispose.family<ToReview?, int>(
  (ref, orderId) =>
      ref.watch(toReviewProvider).value?.where((r) => r.orderId == orderId).firstOrNull,
);

final craftsmanReviewsProvider = FutureProvider.autoDispose.family<ReviewPage, int>(
  (ref, id) => ref.watch(reviewsRepositoryProvider).forCraftsman(id),
);

final sellerReviewsProvider = FutureProvider.autoDispose.family<ReviewPage, int>(
  (ref, id) => ref.watch(reviewsRepositoryProvider).forSeller(id),
);

final productReviewsProvider = FutureProvider.autoDispose.family<ReviewPage, int>(
  (ref, id) => ref.watch(reviewsRepositoryProvider).forProduct(id),
);
