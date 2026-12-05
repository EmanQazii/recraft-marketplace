/// One calendar day of a feed, newest first.
class DayGroup<T> {
  const DayGroup(this.day, this.items);

  /// Local midnight of the day.
  final DateTime day;
  final List<T> items;
}

/// Splits [items], already sorted newest first, into runs of the same local day.
List<DayGroup<T>> groupByDay<T>(Iterable<T> items, DateTime Function(T item) at) {
  final groups = <DayGroup<T>>[];
  for (final item in items) {
    final local = at(item).toLocal();
    final day = DateTime(local.year, local.month, local.day);
    if (groups.isEmpty || groups.last.day != day) {
      groups.add(DayGroup(day, [item]));
    } else {
      groups.last.items.add(item);
    }
  }
  return groups;
}
