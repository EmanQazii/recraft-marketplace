import 'explore_fixtures.dart';

/// An approved seller, not a craftsman.
const sellerCapabilities = {
  'is_admin': false,
  'seller': {'profile_id': 3, 'status': 'approved', 'active': true},
  'craftsman': {'profile_id': null, 'status': null, 'active': false},
  'features': {
    'list_material': {'allowed': true, 'reason': null},
    'manage_craft': {'allowed': false, 'reason': 'Activate a craftsman profile to unlock this.'},
  },
  'activity_chips': ['buying', 'selling'],
  'studio_chips': ['sell'],
};

const sellerProfile = {
  'id': 3,
  'status': 'approved',
  'business_name': 'Multan Timber Yard',
  'offers_delivery': true,
  'location': {'lat': 30.2, 'lng': 71.47},
  'address_text': 'Gulgasht',
  'city': 'Multan',
};

const sellerStats = {
  'seller': {
    'profile_status': 'approved',
    'listings_by_status': {'active': 2, 'pending_review': 1},
    'orders_by_status': {'placed': 1, 'confirmed': 1},
    'sales_count': 0,
    'sales_total': 0,
    'units_sold': 0,
    'response_rate': {'rate': null, 'answered': 0, 'missed': 0},
    'top_listings': <Object>[],
  },
  'craftsman': null,
};

Map<String, Object?> sellerListing(
  int id,
  String title, {
  String status = 'active',
  int price = 180,
  bool withPhoto = true,
  String? rejectionReason,
}) => {
  'id': id,
  'seller_id': 3,
  'material_type': {
    'id': 11,
    'slug': 'fir',
    'name': 'Fir',
    'category_slug': 'solid-wood',
    'has_grain': true,
  },
  'title': title,
  'description': 'Dry offcuts from a door order.',
  'length_mm': 900,
  'width_mm': 150,
  'thickness_mm': 25,
  'quantity': 8,
  'grade': 'B',
  'colour': null,
  'finish': null,
  'price': price,
  'weight_override_kg': null,
  'weight_kg': 1.7,
  'delivery_available': true,
  'location': null,
  'status': status,
  'rejection_reason': rejectionReason,
  'submitted_at': null,
  'published_at': null,
  'created_at': '2026-12-01T10:00:00Z',
  'updated_at': '2026-12-01T10:00:00Z',
  'images': [
    if (withPhoto)
      {
        'id': 40 + id,
        'url': 'http://img.test/$id.jpg',
        'thumb_url': 'http://img.test/$id-t.jpg',
        'width': 800,
        'height': 600,
        'size_bytes': 1000,
        'content_type': 'image/jpeg',
        'is_primary': true,
        'sort_order': 0,
      },
  ],
  'missing_for_submit': [if (!withPhoto && status == 'draft') 'photo'],
  'allowed_actions': switch (status) {
    'draft' => ['edit', 'add_image', 'submit'],
    'active' => ['edit', 'add_image', 'archive', 'mark_sold_out'],
    'rejected' || 'pending_review' => ['edit', 'add_image'],
    'archived' => ['relist'],
    _ => <String>[],
  },
};

/// A purchase request to the seller, from Hamza Ali.
Map<String, Object?> sellerOrder(int id, {String status = 'placed', List<String>? actions}) => {
  ...order(id, status: status),
  'my_role': 'provider',
  'contact': {
    'name': 'Hamza Ali',
    'phone': status == 'placed' ? null : '03001112222',
    'phone_visible': status != 'placed',
    'note': 'Phone numbers are shared once you accept the request.',
  },
  'actions': actions ?? (status == 'placed' ? ['confirm', 'reject', 'revise_fee'] : ['cancel']),
};
