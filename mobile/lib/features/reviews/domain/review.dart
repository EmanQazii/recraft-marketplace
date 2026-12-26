import 'package:flutter/foundation.dart' show immutable;

import '../../explore/domain/common.dart' show Json;

/// A published review (backend `ReviewOut`): about a craftsman (jobs, products) or a seller
/// (material orders), with the reviewee's one reply.
@immutable
class Review {
  const Review({
    required this.id,
    required this.rating,
    required this.reviewerName,
    required this.createdAt,
    this.comment,
    this.subject,
    this.reply,
  });

  factory Review.fromJson(Json json) => Review(
    id: json['id'] as int,
    rating: json['rating'] as int,
    comment: json['comment'] as String?,
    reviewerName: json['reviewer_name'] as String,
    subject: (json['product_title'] ?? json['item_title']) as String?,
    reply: json['reply'] as String?,
    createdAt: DateTime.parse(json['created_at'] as String),
  );

  final int id;
  final int rating;
  final String? comment;

  /// First name only, as the backend shows it publicly.
  final String reviewerName;

  /// What was bought: the product or the order's first item.
  final String? subject;
  final String? reply;
  final DateTime createdAt;
}

/// One page of a profile's or product's reviews, with its average.
@immutable
class ReviewPage {
  const ReviewPage({required this.items, required this.total, this.average, this.count = 0});

  factory ReviewPage.fromJson(Json json) {
    final summary = json['summary'] as Json;
    return ReviewPage(
      items: [for (final r in json['items'] as List) Review.fromJson(r as Json)],
      total: json['total'] as int,
      average: (summary['rating_avg'] as num?)?.toDouble(),
      count: summary['rating_count'] as int,
    );
  }

  final List<Review> items;
  final int total;
  final double? average;
  final int count;
}

/// A completed job or order the user has not reviewed yet (backend `ToReviewOut`).
@immutable
class ToReview {
  const ToReview({
    required this.title,
    required this.providerName,
    this.jobId,
    this.orderId,
    this.sellerId,
    this.completedAt,
  });

  factory ToReview.fromJson(Json json) => ToReview(
    jobId: json['job_id'] as int?,
    orderId: json['order_id'] as int?,
    sellerId: json['seller_id'] as int?,
    providerName: json['provider_name'] as String,
    title: json['title'] as String,
    completedAt: json['completed_at'] == null
        ? null
        : DateTime.parse(json['completed_at'] as String),
  );

  final int? jobId;
  final int? orderId;

  /// Set when the review is about a seller (a material order); otherwise a craftsman.
  final int? sellerId;
  final String providerName;
  final String title;
  final DateTime? completedAt;

  String get key => jobId != null ? 'job:$jobId' : 'order:$orderId';
}
