import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../reviews_strings.dart';

/// A rating shown as five stars.
class StarRow extends StatelessWidget {
  const StarRow({super.key, required this.rating, this.size = 16});

  final int rating;
  final double size;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Semantics(
      label: ReviewsStrings.stars(rating),
      excludeSemantics: true,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var i = 1; i <= 5; i++)
            Icon(
              i <= rating ? Icons.star_rounded : Icons.star_outline_rounded,
              size: size,
              color: i <= rating ? palette.warm : palette.textSubtle,
            ),
        ],
      ),
    );
  }
}

/// Five tappable stars for choosing a rating from 1 to 5.
class StarPicker extends StatelessWidget {
  const StarPicker({super.key, required this.rating, required this.onChanged, this.size = 40});

  /// 0 while nothing is chosen.
  final int rating;
  final ValueChanged<int> onChanged;
  final double size;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 1; i <= 5; i++)
          Semantics(
            button: true,
            selected: i == rating,
            label: '${ReviewsStrings.stars(i)}, ${ReviewsStrings.starLabels[i - 1]}',
            excludeSemantics: true,
            child: InkResponse(
              radius: size * 0.6,
              onTap: () => onChanged(i),
              child: Padding(
                padding: const EdgeInsets.all(2),
                child: Icon(
                  i <= rating ? Icons.star_rounded : Icons.star_outline_rounded,
                  size: size,
                  color: i <= rating ? palette.warm : palette.textSubtle,
                ),
              ),
            ),
          ),
      ],
    );
  }
}
