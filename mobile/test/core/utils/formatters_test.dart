import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/utils/formatters.dart';

/// Day headings go by the calendar day, not by 24-hour periods.
void main() {
  group('Formats.day', () {
    test('just after midnight, a time from late yesterday is Yesterday', () {
      final now = DateTime(2026, 12, 26, 0, 1);
      expect(Formats.day(DateTime(2026, 12, 25, 23, 58), now: now), 'Yesterday');
      expect(Formats.day(DateTime(2026, 12, 26, 0, 0), now: now), 'Today');
    });

    test('30 hours ago is two days back before 6 am, so it shows the date', () {
      final early = DateTime(2026, 12, 26, 3);
      final when = early.subtract(const Duration(hours: 30));
      expect(Formats.daysAgo(when, now: early), 2);
      expect(Formats.day(when, now: early), Formats.date(when));
    });

    test('30 hours ago is Yesterday later in the day', () {
      final later = DateTime(2026, 12, 26, 10);
      expect(Formats.day(later.subtract(const Duration(hours: 30)), now: later), 'Yesterday');
    });

    test('counts across month and year ends', () {
      expect(Formats.daysAgo(DateTime(2027, 2, 28, 20), now: DateTime(2027, 3, 1, 8)), 1);
      expect(Formats.daysAgo(DateTime(2026, 12, 31, 23), now: DateTime(2027, 1, 1, 1)), 1);
    });
  });
}
