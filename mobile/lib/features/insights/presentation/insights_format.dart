import '../../../core/utils/formatters.dart';
import '../domain/insights.dart';
import '../insights_strings.dart';

/// A metric value in its unit: `PKR 8,500`, `62%`, `4.5`, `12`.
String insightValue(double? value, String unit) {
  if (value == null) return '–';
  return switch (unit) {
    'rs' => Formats.money(value.round()),
    'percent' => '${_trim(value)}%',
    'rating' => value.toStringAsFixed(1),
    'hours' => '${_trim(value)} h',
    _ => value == value.roundToDouble() ? Formats.grouped(value.round()) : _trim(value),
  };
}

String _trim(double v) => v == v.roundToDouble() ? v.round().toString() : v.toStringAsFixed(1);

/// Direction of a change, for the arrow.
enum Trend { up, down, flat, none }

/// "Up 12%", "Down 3 points", "New this period", "Right now".
(String, Trend) insightChange(InsightsMetric m) {
  if (!m.compared) return (InsightsStrings.rightNow, Trend.none);
  final value = m.value, previous = m.previous;
  if (value == null) return (InsightsStrings.noData, Trend.none);
  if (previous == null || previous == 0) {
    return value > 0 ? (InsightsStrings.fresh, Trend.up) : (InsightsStrings.same, Trend.flat);
  }
  // Rates and ratings change by points; everything else by percent.
  final points = m.unit == 'percent' || m.unit == 'rating';
  final diff = points ? value - previous : (value - previous) * 100 / previous;
  final shown = points && m.unit == 'rating'
      ? diff.abs().toStringAsFixed(1)
      : diff.abs().round().toString();
  if (shown == '0' || shown == '0.0') return (InsightsStrings.same, Trend.flat);
  final text = points ? '$shown ${m.unit == 'rating' ? 'stars' : 'points'}' : '$shown%';
  return diff > 0 ? (InsightsStrings.up(text), Trend.up) : (InsightsStrings.down(text), Trend.down);
}
