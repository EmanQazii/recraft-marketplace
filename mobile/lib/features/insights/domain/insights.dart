import '../../explore/domain/common.dart';

/// Whose insights: the seller's (`/sellers/me/insights`) or the craftsman's
/// (`/craftsmen/me/insights`).
enum InsightsRole {
  seller('/sellers/me/insights'),
  craftsman('/craftsmen/me/insights');

  const InsightsRole(this.path);

  final String path;
}

/// The period choices on the Insights screen. Days are the phone's local days, which for
/// ReCraft's users are Pakistan days, the same as the backend's.
enum InsightsRange {
  thisMonth,
  lastMonth,
  last90Days;

  /// First and last day, both inclusive.
  (DateTime, DateTime) days(DateTime now) {
    final today = DateTime(now.year, now.month, now.day);
    return switch (this) {
      thisMonth => (DateTime(today.year, today.month), today),
      lastMonth => (DateTime(today.year, today.month - 1), DateTime(today.year, today.month, 0)),
      last90Days => (today.subtract(const Duration(days: 89)), today),
    };
  }

  Map<String, String> query(DateTime now) {
    final (start, end) = days(now);
    return {'start': isoDay(start), 'end': isoDay(end)};
  }
}

String isoDay(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

/// One headline number against the previous period of the same length.
class InsightsMetric {
  const InsightsMetric({
    required this.key,
    required this.label,
    required this.unit,
    this.value,
    this.previous,
    this.compared = true,
    this.hint,
  });

  factory InsightsMetric.fromJson(Json json) => InsightsMetric(
    key: json['key'] as String,
    label: json['label'] as String,
    unit: json['unit'] as String,
    value: (json['value'] as num?)?.toDouble(),
    previous: (json['previous'] as num?)?.toDouble(),
    compared: json['compared'] as bool? ?? true,
    hint: json['hint'] as String?,
  );

  final String key;
  final String label;

  /// `count`, `rs`, `percent`, `rating` or `hours`.
  final String unit;
  final double? value;
  final double? previous;

  /// False for a right-now count, which has no previous period.
  final bool compared;
  final String? hint;
}

class InsightsPoint {
  const InsightsPoint(this.day, this.values);

  final DateTime day;
  final Map<String, double> values;
}

/// A chart over the period: one value per line for each day or month.
class InsightsSeries {
  const InsightsSeries({
    required this.key,
    required this.title,
    required this.unit,
    required this.lines,
    required this.points,
  });

  factory InsightsSeries.fromJson(Json json) => InsightsSeries(
    key: json['key'] as String,
    title: json['title'] as String,
    unit: json['unit'] as String,
    lines: [
      for (final l in json['lines'] as List) ((l as Json)['key'] as String, l['label'] as String),
    ],
    points: [
      for (final p in json['points'] as List)
        InsightsPoint(DateTime.parse((p as Json)['bucket'] as String), {
          for (final e in (p['values'] as Json).entries) e.key: (e.value as num).toDouble(),
        }),
    ],
  );

  final String key;
  final String title;
  final String unit;
  final List<(String, String)> lines;
  final List<InsightsPoint> points;

  double total(String line) => points.fold(0, (sum, p) => sum + (p.values[line] ?? 0));
}

class InsightsTable {
  const InsightsTable({required this.key, required this.title, required this.rows, this.note});

  factory InsightsTable.fromJson(Json json) => InsightsTable(
    key: json['key'] as String,
    title: json['title'] as String,
    note: json['note'] as String?,
    rows: [for (final r in json['rows'] as List) r as Json],
  );

  final String key;
  final String title;
  final String? note;
  final List<Json> rows;
}

/// `GET /sellers/me/insights` or `/craftsmen/me/insights`: the same shape as an admin
/// analytics report, for the signed-in provider only.
class Insights {
  const Insights({
    required this.title,
    required this.start,
    required this.end,
    required this.metrics,
    required this.series,
    required this.tables,
    required this.notes,
  });

  factory Insights.fromJson(Json json) {
    final period = json['period'] as Json;
    return Insights(
      title: json['title'] as String,
      start: DateTime.parse(period['start'] as String),
      end: DateTime.parse(period['end'] as String),
      metrics: [for (final m in json['metrics'] as List) InsightsMetric.fromJson(m as Json)],
      series: [for (final s in json['series'] as List) InsightsSeries.fromJson(s as Json)],
      tables: [for (final t in json['tables'] as List) InsightsTable.fromJson(t as Json)],
      notes: [for (final n in json['notes'] as List? ?? const []) n as String],
    );
  }

  final String title;
  final DateTime start;
  final DateTime end;
  final List<InsightsMetric> metrics;
  final List<InsightsSeries> series;
  final List<InsightsTable> tables;
  final List<String> notes;

  InsightsMetric? metric(String key) => metrics.where((m) => m.key == key).firstOrNull;
  InsightsSeries? chart(String key) => series.where((s) => s.key == key).firstOrNull;
  InsightsTable? table(String key) => tables.where((t) => t.key == key).firstOrNull;
}
