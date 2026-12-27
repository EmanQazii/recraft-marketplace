/// Phone numbers stay inside ReCraft: the app never shows another person's number, even when
/// the backend would share it (after an order is confirmed or a quote accepted), and masks any
/// number written into a chat message. People arrange everything through Chat instead.
abstract final class PhonePrivacy {
  /// What a hidden number reads as, matching the backend's own mask.
  static const mask = '[phone hidden]';

  /// Ten or more digits, allowing a leading + and spaces or dashes between them, so prices,
  /// quantities and order numbers are left alone.
  static final pattern = RegExp(r'\+?\d(?:[\s-]?\d){9,}');

  /// [text] with every phone-like number replaced by [mask].
  static String hide(String text) => text.replaceAll(pattern, mask);
}
