import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';

/// Figma step introduction: a 28 px condensed title and a muted line under it.
class StepIntro extends StatelessWidget {
  const StepIntro({super.key, required this.title, required this.body});

  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            title,
            style: type.title.copyWith(fontSize: 28, height: 1.3, color: palette.textStrong),
          ),
        ),
        const SizedBox(height: 6),
        Text(body, style: type.bodySmall.copyWith(height: 1.3, color: palette.textSubtle)),
      ],
    );
  }
}
