import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/network/safe_log_interceptor.dart';

void main() {
  test('passwords, tokens and phone numbers are hidden from the debug log', () {
    final clean = SafeLogInterceptor.redact({
      'email': 'amina@example.com',
      'password': 'secret123',
      'access_token': 'abc.def',
      'user': {'full_name': 'Amina', 'phone': '03001234567'},
      'contact': [
        {'phone': '+923001234567', 'city': 'Lahore'},
      ],
      'note': 'Call me on 0300 123 4567 after 5',
      'quantity': 3,
    });

    expect(clean, {
      'email': 'amina@example.com',
      'password': SafeLogInterceptor.hidden,
      'access_token': SafeLogInterceptor.hidden,
      'user': {'full_name': 'Amina', 'phone': SafeLogInterceptor.hidden},
      'contact': [
        {'phone': SafeLogInterceptor.hidden, 'city': 'Lahore'},
      ],
      'note': 'Call me on ${SafeLogInterceptor.hidden} after 5',
      'quantity': 3,
    });
  });

  test('short numbers such as prices and ids are left alone', () {
    expect(SafeLogInterceptor.redact('Order RC-1042 for Rs 12500'), 'Order RC-1042 for Rs 12500');
  });
}
