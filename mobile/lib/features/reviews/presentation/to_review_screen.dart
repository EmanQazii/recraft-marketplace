import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../application/reviews_providers.dart';
import '../reviews_strings.dart';
import 'widgets/rate_prompt_card.dart';

/// Every completed order and job the user has not reviewed yet, newest first. Material orders
/// rate the seller; product orders and jobs rate the craftsman.
class ToReviewScreen extends ConsumerWidget {
  const ToReviewScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final list = ref.watch(toReviewProvider);
    return Scaffold(
      appBar: const AppHeaderBar(title: ReviewsStrings.toReviewTitle),
      body: RefreshIndicator(
        color: palette.primary,
        onRefresh: () => ref.refresh(toReviewProvider.future),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          children: [
            const SizedBox(height: AppSpacing.sm),
            ...switch (list) {
              AsyncData(:final value) when value.isEmpty => [
                const EmptyState(
                  icon: Icons.star_outline_rounded,
                  title: ReviewsStrings.nothingToReviewTitle,
                  message: ReviewsStrings.nothingToReviewBody,
                ),
              ],
              AsyncData(:final value) => [
                Text(
                  ReviewsStrings.toReviewBody,
                  style: type.note.copyWith(color: palette.textSubtle),
                ),
                const SizedBox(height: AppSpacing.sm),
                for (final s in value)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: RatePromptCard(key: ValueKey(s.key), subject: s, showTitle: true),
                  ),
              ],
              AsyncError(:final error) => [
                EmptyState(
                  icon: Icons.cloud_off_outlined,
                  title: ReviewsStrings.toReviewTitle,
                  message: error is ApiException ? error.message : '',
                  action: AppButton.secondary(
                    label: 'Try Again',
                    expand: false,
                    onPressed: () => ref.invalidate(toReviewProvider),
                  ),
                ),
              ],
              _ => [
                const Skeleton(height: 96, radius: 15),
                const SizedBox(height: 10),
                const Skeleton(height: 96, radius: 15),
              ],
            },
            const SizedBox(height: AppSpacing.lg),
          ],
        ),
      ),
    );
  }
}
