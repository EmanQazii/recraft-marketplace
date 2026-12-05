/// Display formats used across the app. Values arrive from the backend in base units
/// (rupees, millimetres, kilometres).
abstract final class Formats {
  /// `8500` → `PKR 8,500`.
  static String money(int rupees) => 'PKR ${grouped(rupees)}';

  /// `8500` → `8,500`.
  static String grouped(int value) {
    final digits = value.abs().toString();
    final out = StringBuffer(value < 0 ? '-' : '');
    for (var i = 0; i < digits.length; i++) {
      if (i > 0 && (digits.length - i) % 3 == 0) out.write(',');
      out.write(digits[i]);
    }
    return out.toString();
  }

  /// Millimetres as inches, the unit buyers in Pakistan use for timber: `457` → `18`,
  /// `38` → `1.5`.
  static String inches(int mm) {
    final value = mm / 25.4;
    final rounded = (value * 2).round() / 2; // nearest half inch
    return rounded == rounded.roundToDouble()
        ? rounded.toStringAsFixed(0)
        : rounded.toStringAsFixed(1);
  }

  /// `18 × 6 × 2 in`. Null sides are skipped; all null gives null.
  static String? dimensions(int? length, int? width, [int? thickness]) {
    final sides = [length, width, thickness].whereType<int>().map(inches).toList();
    return sides.isEmpty ? null : '${sides.join(' × ')} in';
  }

  /// `2.4 km`, or `850 m` under one kilometre.
  static String distance(double km) =>
      km < 1 ? '${(km * 1000).round()} m' : '${km.toStringAsFixed(km < 10 ? 1 : 0)} km';

  /// `4.8`.
  static String rating(double value) => value.toStringAsFixed(1);

  /// `1 piece`, `8 pieces`.
  static String count(int n, String singular, [String? plural]) =>
      '$n ${n == 1 ? singular : (plural ?? '${singular}s')}';

  static const _months = [
    'January',
    'February',
    'March',
    'April',
    'May',
    'June',
    'July',
    'August',
    'September',
    'October',
    'November',
    'December',
  ];

  /// `4 December 2026`, in local time.
  static String date(DateTime when) {
    final d = when.toLocal();
    return '${d.day} ${_months[d.month - 1]} ${d.year}';
  }

  /// `4 Dec 2026`, in local time, for tight rows.
  static String shortDate(DateTime when) {
    final d = when.toLocal();
    return '${d.day} ${_months[d.month - 1].substring(0, 3)} ${d.year}';
  }

  /// `4 Dec, 3:05 PM`, in local time.
  static String dateTime(DateTime when) {
    final d = when.toLocal();
    final hour = d.hour % 12 == 0 ? 12 : d.hour % 12;
    final minute = d.minute.toString().padLeft(2, '0');
    return '${d.day} ${_months[d.month - 1].substring(0, 3)}, $hour:$minute ${d.hour < 12 ? 'AM' : 'PM'}';
  }
}
