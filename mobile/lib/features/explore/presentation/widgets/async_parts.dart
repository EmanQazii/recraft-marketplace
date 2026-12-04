import 'package:flutter/material.dart';

import '../../../../core/network/api_exception.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../explore_strings.dart';

/// A row of [count] shimmer boxes while a horizontal list loads.
class SkeletonStrip extends StatelessWidget {
  const SkeletonStrip({super.key, required this.width, required this.height, this.count = 4});

  final double width;
  final double height;
  final int count;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: height,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        physics: const NeverScrollableScrollPhysics(),
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
        itemCount: count,
        separatorBuilder: (_, _) => const SizedBox(width: 12),
        itemBuilder: (_, _) => Skeleton(width: width, height: height, radius: 14),
      ),
    );
  }
}

/// One-line error with a retry link, for a section that failed to load.
class InlineError extends StatelessWidget {
  const InlineError({super.key, required this.error, required this.onRetry});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final message = error is ApiException
        ? (error as ApiException).message
        : ExploreStrings.loadFailed;
    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.pageGutter,
        vertical: AppSpacing.xs,
      ),
      child: Row(
        children: [
          Icon(Icons.cloud_off_outlined, size: 18, color: palette.textSubtle),
          const SizedBox(width: AppSpacing.xs),
          Expanded(
            child: Text(message, style: context.type.note.copyWith(color: palette.textSubtle)),
          ),
          TextButton(
            onPressed: onRetry,
            style: TextButton.styleFrom(foregroundColor: palette.accent),
            child: const Text(ExploreStrings.retry),
          ),
        ],
      ),
    );
  }
}
