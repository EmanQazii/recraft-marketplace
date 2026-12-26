import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../domain/insights.dart';
import '../insights_format.dart';

/// A small grouped bar chart of one [InsightsSeries]: one bar per line for each day or month,
/// with the period's total beside each line in the legend.
class InsightsBars extends StatelessWidget {
  const InsightsBars({super.key, required this.series, required this.colors});

  final InsightsSeries series;

  /// One colour per line, in order.
  final List<Color> colors;

  static const _height = 120.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final points = series.points;
    final top = points.fold<double>(
      0,
      (m, p) => math.max(m, p.values.values.fold<double>(0, math.max)),
    );
    final monthly = points.length > 1 && points[1].day.difference(points[0].day).inDays > 1;
    String label(DateTime d) => monthly
        ? Formats.shortDate(d).split(' ').skip(1).join(' ')
        : Formats.shortDate(d).split(' ').take(2).join(' ');
    final summary = [
      for (final (i, (key, name)) in series.lines.indexed)
        '$name ${insightValue(series.total(key), series.unit)}${i < series.lines.length - 1 ? ',' : ''}',
    ].join(' ');

    return Semantics(
      label: '${series.title}: $summary',
      excludeSemantics: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 14,
            runSpacing: 6,
            children: [
              for (final (i, (key, name)) in series.lines.indexed)
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      width: 10,
                      height: 10,
                      decoration: BoxDecoration(
                        color: colors[i % colors.length],
                        borderRadius: BorderRadius.circular(3),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Text('$name ', style: type.caption.copyWith(color: palette.textMuted)),
                    Text(
                      insightValue(series.total(key), series.unit),
                      style: type.caption.copyWith(
                        color: palette.textStrong,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
            ],
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: _height,
            child: top == 0
                ? Align(
                    alignment: Alignment.bottomCenter,
                    child: Container(height: 2, color: palette.line),
                  )
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      for (final p in points)
                        Expanded(
                          child: Padding(
                            padding: EdgeInsets.symmetric(horizontal: points.length > 20 ? 1 : 4),
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                for (final (i, (key, _)) in series.lines.indexed)
                                  Expanded(
                                    child: Align(
                                      alignment: Alignment.bottomCenter,
                                      child: FractionallySizedBox(
                                        heightFactor: math.max((p.values[key] ?? 0) / top, 0.015),
                                        widthFactor: 1,
                                        child: DecoratedBox(
                                          decoration: BoxDecoration(
                                            color: (p.values[key] ?? 0) == 0
                                                ? palette.line
                                                : colors[i % colors.length],
                                            borderRadius: const BorderRadius.vertical(
                                              top: Radius.circular(3),
                                            ),
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
          ),
          const SizedBox(height: 6),
          if (points.isNotEmpty)
            Row(
              children: [
                Text(
                  label(points.first.day),
                  style: type.micro.copyWith(color: palette.textSubtle),
                ),
                const Spacer(),
                if (points.length > 1)
                  Text(
                    label(points.last.day),
                    style: type.micro.copyWith(color: palette.textSubtle),
                  ),
              ],
            ),
        ],
      ),
    );
  }
}
