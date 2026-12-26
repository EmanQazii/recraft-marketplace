import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../application/reviews_providers.dart';
import '../data/reviews_repository.dart';
import '../domain/review.dart';
import '../reviews_strings.dart';
import 'widgets/stars.dart';

/// Writes a review of [subject] in a bottom sheet: stars (required) and a comment. Completes
/// with true once the review is posted.
Future<bool> showReviewSheet(BuildContext context, ToReview subject, {int rating = 0}) async {
  final posted = await showModalBottomSheet<bool>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    builder: (context) => _ReviewSheet(subject: subject, initialRating: rating),
  );
  return posted ?? false;
}

class _ReviewSheet extends ConsumerStatefulWidget {
  const _ReviewSheet({required this.subject, required this.initialRating});

  final ToReview subject;
  final int initialRating;

  @override
  ConsumerState<_ReviewSheet> createState() => _ReviewSheetState();
}

class _ReviewSheetState extends ConsumerState<_ReviewSheet> {
  late int _rating = widget.initialRating;
  final _comment = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  Future<void> _post() async {
    if (_rating == 0) {
      setState(() => _error = ReviewsStrings.ratingRequired);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final text = _comment.text.trim();
      await ref
          .read(reviewsRepositoryProvider)
          .create(widget.subject, rating: _rating, comment: text.isEmpty ? null : text);
      ref.invalidate(toReviewProvider);
      if (mounted) Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final s = widget.subject;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                ReviewsStrings.rateWho(s.providerName),
                style: type.headline.copyWith(fontSize: 24, color: palette.textStrong),
              ),
              const SizedBox(height: 4),
              Text(s.title, style: type.bodySmall.copyWith(color: palette.textSubtle)),
              const SizedBox(height: AppSpacing.md),
              Center(
                child: StarPicker(
                  rating: _rating,
                  onChanged: (r) => setState(() {
                    _rating = r;
                    _error = null;
                  }),
                ),
              ),
              const SizedBox(height: 4),
              Center(
                child: Text(
                  _rating == 0
                      ? ReviewsStrings.ratingLabel
                      : ReviewsStrings.starLabels[_rating - 1],
                  style: type.note.copyWith(color: palette.textSubtle),
                ),
              ),
              const SizedBox(height: AppSpacing.md),
              TextField(
                controller: _comment,
                maxLines: 3,
                maxLength: 1000,
                textCapitalization: TextCapitalization.sentences,
                decoration: const InputDecoration(
                  labelText: ReviewsStrings.commentLabel,
                  hintText: ReviewsStrings.commentHint,
                  counterText: '',
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: AppSpacing.xs),
                Text(_error!, style: type.note.copyWith(color: palette.danger)),
              ],
              const SizedBox(height: AppSpacing.md),
              AppButton.primary(label: ReviewsStrings.submit, loading: _busy, onPressed: _post),
              const SizedBox(height: 10),
              AppButton.secondary(
                label: ReviewsStrings.notNow,
                onPressed: _busy ? null : () => Navigator.pop(context, false),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
