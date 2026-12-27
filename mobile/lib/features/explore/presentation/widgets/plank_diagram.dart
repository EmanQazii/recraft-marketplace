import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/surfaces/wood.dart';

/// One piece drawn as a grained plank, with its length above, its width beside it and its
/// thickness below, in the app's usual inches.
class PlankDiagram extends StatelessWidget {
  const PlankDiagram({
    super.key,
    required this.lengthMm,
    required this.widthMm,
    required this.thicknessMm,
  });

  final int lengthMm;
  final int widthMm;
  final int thicknessMm;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final measure = type.micro.copyWith(
      fontWeight: FontWeight.w700,
      color: palette.accent,
      fontFeatures: const [FontFeature.tabularFigures()],
    );
    Widget line({bool vertical = false}) => vertical
        ? Expanded(child: Container(width: 1, color: palette.accent))
        : Expanded(child: Container(height: 1, color: palette.accent));
    return Semantics(
      label:
          '${Formats.inches(lengthMm)} by ${Formats.inches(widthMm)} by '
          '${Formats.inches(thicknessMm)} inches',
      excludeSemantics: true,
      child: SizedBox(
        height: 128,
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Padding(
                padding: const EdgeInsets.only(left: 8),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        line(),
                        Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 6),
                          child: Text('${Formats.inches(lengthMm)} in long', style: measure),
                        ),
                        line(),
                      ],
                    ),
                    const SizedBox(height: 8),
                    // Full width: the wood has no size of its own, and this column does not
                    // stretch its children.
                    SizedBox(
                      height: 64,
                      width: double.infinity,
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(6),
                          boxShadow: const [
                            BoxShadow(color: Color(0x298A5A2B), offset: Offset(0, 3)),
                          ],
                        ),
                        child: WoodSurface(
                          cut: WoodCut.band,
                          seed: lengthMm + widthMm,
                          borderRadius: BorderRadius.circular(6),
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      '${Formats.inches(thicknessMm)} in thick',
                      style: type.micro.copyWith(
                        fontWeight: FontWeight.w600,
                        color: palette.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 6),
            SizedBox(
              width: 40,
              child: Padding(
                padding: const EdgeInsets.only(top: 24),
                child: SizedBox(
                  height: 64,
                  child: Column(
                    children: [
                      line(vertical: true),
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 2),
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            '${Formats.inches(widthMm)} in\nwide',
                            textAlign: TextAlign.center,
                            style: measure.copyWith(height: 1.15),
                          ),
                        ),
                      ),
                      line(vertical: true),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
