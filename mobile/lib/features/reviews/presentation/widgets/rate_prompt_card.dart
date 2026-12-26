import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../domain/review.dart';
import '../../reviews_strings.dart';
import '../review_sheet.dart';
import 'stars.dart';

/// "How was Multan Timber Yard?" with five stars; a tap opens the review sheet at that rating.
class RatePromptCard extends StatelessWidget {
  const RatePromptCard({super.key, required this.subject, this.showTitle = false});

  final ToReview subject;

  /// Shows what was bought under the name (the To Review list).
  final bool showTitle;

  Future<void> _open(BuildContext context, int rating) async {
    final messenger = ScaffoldMessenger.of(context);
    if (await showReviewSheet(context, subject, rating: rating)) {
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(const SnackBar(content: Text(ReviewsStrings.thanks)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            ReviewsStrings.rateWho(subject.providerName),
            style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
          ),
          if (showTitle) ...[
            const SizedBox(height: 2),
            Text(
              [
                subject.title,
                if (subject.completedAt != null) ReviewsStrings.completed(subject.completedAt!),
              ].join(' · '),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: type.micro.copyWith(color: palette.textSubtle),
            ),
          ],
          const SizedBox(height: 8),
          StarPicker(rating: 0, size: 34, onChanged: (r) => _open(context, r)),
        ],
      ),
    );
  }
}
