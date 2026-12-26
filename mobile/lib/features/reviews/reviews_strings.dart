import '../../core/utils/formatters.dart';

/// Copy for writing and reading reviews.
abstract final class ReviewsStrings {
  static const toReview = 'To Review';
  static String toReviewCount(int n) => 'To Review ($n)';
  static const toReviewTitle = 'Leave a Review';
  static const toReviewBody =
      'Tell others how it went. Reviews appear on the profile and help good sellers and '
      'craftsmen get found.';
  static const nothingToReviewTitle = 'Nothing to review';
  static const nothingToReviewBody =
      'When an order or a job is completed, you can rate the seller or craftsman here.';
  static const rate = 'Rate';
  static String rateWho(String name) => 'How was $name?';
  static String completed(DateTime at) => 'Completed ${Formats.date(at)}';

  static const ratingLabel = 'Your rating';
  static const ratingRequired = 'Choose from 1 to 5 stars.';
  static const commentLabel = 'Comment (optional)';
  static const commentHint = 'What went well, and what could be better?';
  static const submit = 'Post Review';
  static const notNow = 'Not Now';
  static const thanks = 'Thanks! Your review is posted.';
  static const starLabels = ['Poor', 'Fair', 'Good', 'Very good', 'Excellent'];
  static String stars(int n) => Formats.count(n, 'star');

  static const reviews = 'Reviews';
  static const noReviewsYet = 'No reviews yet.';
  static String summary(double average, int count) =>
      '${Formats.rating(average)} · ${Formats.count(count, 'review')}';
  static String replyFrom(String name) => 'Reply from $name';
}
