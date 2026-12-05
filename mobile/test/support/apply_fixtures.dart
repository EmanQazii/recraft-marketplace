/// A buyer who has not applied for anything.
Map<String, Object?> capabilitiesWith({String? seller, String? craftsman}) => {
  'is_admin': false,
  'seller': {
    'profile_id': seller == null ? null : 3,
    'status': seller,
    'active': seller == 'approved',
  },
  'craftsman': {
    'profile_id': craftsman == null ? null : 4,
    'status': craftsman,
    'active': craftsman == 'approved',
  },
  'features': {
    'list_material': {'allowed': seller == 'approved', 'reason': null},
    'manage_craft': {'allowed': craftsman == 'approved', 'reason': null},
  },
  'activity_chips': ['buying'],
  'studio_chips': <String>[],
};

Map<String, Object?> sellerProfile({String status = 'draft', Map<String, Object?>? body}) => {
  'id': 3,
  'status': status,
  'business_name': body?['business_name'] ?? 'Raza Wood Studio',
  'location': body?['location'] ?? {'lat': 30.1575, 'lng': 71.5249},
  'address_text': body?['address_text'],
  'city': body?['city'] ?? 'Multan',
  'offers_delivery': body?['offers_delivery'] ?? false,
  'delivery_radius_km': body?['delivery_radius_km'],
  'delivery_base_fee': body?['delivery_base_fee'],
  'delivery_fee_per_km': body?['delivery_fee_per_km'],
  'submitted_at': status == 'pending' ? '2026-12-04T10:00:00Z' : null,
  'reviewed_at': null,
  'rejection_reason': null,
  'suspended_reason': null,
  'missing_for_approval': <String>[],
};

Map<String, Object?> craftsmanProfile({
  String status = 'draft',
  String? reason,
  Map<String, Object?>? body,
  List<String> missing = const [],
}) => {
  'id': 4,
  'status': status,
  'display_name': body?['display_name'] ?? 'Ustad Rafiq',
  'bio': body?['bio'] ?? 'Made-to-order furniture.',
  'years_experience': body?['years_experience'] ?? 8,
  'is_available': true,
  'skill_category_ids': body?['skill_category_ids'] ?? [1],
  'rating_avg': null,
  'rating_count': 0,
  'location': body?['location'] ?? {'lat': 30.1575, 'lng': 71.5249},
  'address_text': null,
  'city': body?['city'] ?? 'Multan',
  'offers_delivery': false,
  'delivery_radius_km': null,
  'delivery_base_fee': null,
  'delivery_fee_per_km': null,
  'submitted_at': null,
  'reviewed_at': null,
  'rejection_reason': reason,
  'suspended_reason': null,
  'missing_for_approval': missing,
};
