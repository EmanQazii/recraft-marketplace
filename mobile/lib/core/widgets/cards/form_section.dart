import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import 'surface_card.dart';

/// Figma form section ("Photos", "Material Information"): a cream card with a 22 px
/// heading, an optional note under it, and the section's fields 14 px apart.
class FormSection extends StatelessWidget {
  const FormSection({super.key, required this.title, required this.children, this.note});

  final String title;
  final String? note;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              title,
              style: type.headline.copyWith(fontSize: 22, color: palette.textStrong),
            ),
          ),
          if (note != null) ...[
            const SizedBox(height: 6),
            Text(note!, style: type.micro.copyWith(fontSize: 13, color: palette.textSubtle)),
          ],
          for (final child in children) ...[const SizedBox(height: 14), child],
        ],
      ),
    );
  }
}
