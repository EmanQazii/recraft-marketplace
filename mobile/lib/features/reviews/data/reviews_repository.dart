import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/network_providers.dart';
import '../../explore/domain/common.dart';
import '../domain/review.dart';

/// `/reviews` and the public review lists on craftsmen, sellers and products.
class ReviewsRepository {
  ReviewsRepository(this._api);

  final ApiClient _api;

  /// Completed jobs and orders the user can still review, newest first.
  Future<List<ToReview>> toWrite() => _api.get(
    '/reviews/to-write',
    decode: (json) => [for (final r in json! as List) ToReview.fromJson(r as Json)],
  );

  /// Reviews the job or the order of [subject]. Jobs and product orders review the
  /// craftsman, material orders the seller.
  Future<Review> create(ToReview subject, {required int rating, String? comment}) => _api.post(
    '/reviews',
    body: {
      'job_id': ?subject.jobId,
      'order_id': ?subject.orderId,
      'rating': rating,
      'comment': ?comment,
    },
    decode: (json) => Review.fromJson(json! as Json),
  );

  Future<ReviewPage> forCraftsman(int id) => _list('/craftsmen/$id/reviews');

  Future<ReviewPage> forSeller(int id) => _list('/sellers/$id/reviews');

  Future<ReviewPage> forProduct(int id) => _list('/products/$id/reviews');

  Future<ReviewPage> _list(String path) => _api.get(
    path,
    query: {'limit': 20},
    authenticated: false,
    decode: (json) => ReviewPage.fromJson(json! as Json),
  );
}

final reviewsRepositoryProvider = Provider<ReviewsRepository>(
  (ref) => ReviewsRepository(ref.watch(apiClientProvider)),
);
