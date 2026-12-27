import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../domain/review.dart';
import '../../reviews_strings.dart';
import 'stars.dart';

/// The reviews of a craftsman, seller or product: the average, then the latest few. Shows
/// nothing while loading fails, so a detail page never breaks over its reviews.
class ReviewList extends ConsumerWidget {
  const ReviewList({super.key, required this.reviews, required this.revieweeName, this.max = 5});

  final AsyncValue<ReviewPage> reviews;

  /// Who replies ("Reply from Multan Timber Yard").
  final String revieweeName;
  final int max;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    return switch (reviews) {
      AsyncData(:final value) when value.items.isEmpty => Text(
        ReviewsStrings.noReviewsYet,
        style: type.bodySmall.copyWith(color: palette.textSubtle),
      ),
      AsyncData(:final value) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (value.average != null)
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.sm),
              child: Row(
                children: [
                  StarRow(rating: value.average!.round(), size: 18),
                  const SizedBox(width: 6),
                  Text(
                    ReviewsStrings.summary(value.average!, value.count),
                    style: type.note.copyWith(color: palette.textStrong),
                  ),
                ],
              ),
            ),
          for (final r in value.items.take(max)) _ReviewTile(review: r, revieweeName: revieweeName),
        ],
      ),
      AsyncError() => const SizedBox.shrink(),
      _ => const Skeleton(height: 72, radius: 12),
    };
  }
}

class _ReviewTile extends StatelessWidget {
  const _ReviewTile({required this.review, required this.revieweeName});

  final Review review;
  final String revieweeName;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final r = review;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.sm),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              StarRow(rating: r.rating, size: 14),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  [r.reviewerName, Formats.date(r.createdAt)].join(' · '),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.micro.copyWith(color: palette.textSubtle),
                ),
              ),
            ],
          ),
          if (r.subject != null)
            Text(r.subject!, style: type.micro.copyWith(color: palette.textSubtle)),
          if (r.comment != null) ...[
            const SizedBox(height: 2),
            Text(r.comment!, style: type.bodySmall.copyWith(color: palette.textStrong)),
          ],
          if (r.reply != null)
            Container(
              margin: const EdgeInsets.only(top: 6),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: palette.tonal,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    ReviewsStrings.replyFrom(revieweeName),
                    style: type.micro.copyWith(
                      fontWeight: FontWeight.w600,
                      color: palette.textStrong,
                    ),
                  ),
                  Text(r.reply!, style: type.note.copyWith(color: palette.textSubtle)),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
