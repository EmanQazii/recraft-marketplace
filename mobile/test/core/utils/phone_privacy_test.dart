import 'package:flutter_test/flutter_test.dart';
import 'package:recraft/core/utils/phone_privacy.dart';
import 'package:recraft/features/chat/domain/conversation.dart';

void main() {
  test('phone numbers in chat messages never reach the screen', () {
    final message = ChatMessage.fromJson({
      'id': 1,
      'mine': false,
      'body': 'Call me on 0300 1234567 or +92-300-765-4321 for pickup',
      'created_at': '2026-12-27T10:00:00Z',
    });
    expect(message.body, 'Call me on ${PhonePrivacy.mask} or ${PhonePrivacy.mask} for pickup');
  });

  test('prices, quantities and order numbers are left as they are', () {
    expect(
      PhonePrivacy.hide('3 pieces for Rs 12500, order RC-1042'),
      '3 pieces for Rs 12500, order RC-1042',
    );
  });
}
