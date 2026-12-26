/// Small, realistic responses for the Explore endpoints.
library;

Map<String, Object?> _image(int id) => {
  'id': id,
  'url': 'http://localhost:8000/media/$id.jpg',
  'thumb_url': 'http://localhost:8000/media/$id-thumb.jpg',
  'width': 800,
  'height': 600,
  'size_bytes': 1000,
  'content_type': 'image/jpeg',
  'is_primary': true,
  'sort_order': 0,
};

const materialTypes = [
  {
    'id': 1,
    'slug': 'solid-wood',
    'name': 'Solid Wood',
    'kind': 'wood',
    'types': [
      {'id': 11, 'slug': 'fir', 'name': 'Fir', 'density_kg_m3': 500, 'has_grain': true},
      {'id': 12, 'slug': 'sheesham', 'name': 'Sheesham', 'density_kg_m3': 770, 'has_grain': true},
    ],
  },
  {'id': 2, 'slug': 'tiles', 'name': 'Ceramic Tiles', 'kind': 'tile', 'types': <Object>[]},
];

const categories = [
  {'id': 1, 'slug': 'furniture', 'name': 'Furniture'},
  {'id': 2, 'slug': 'decor', 'name': 'Home Décor'},
];

Map<String, Object?> listingCard(int id, String title, {int typeId = 11}) => {
  'id': id,
  'title': title,
  'material_type': {
    'id': typeId,
    'slug': 'fir',
    'name': 'Fir',
    'category_slug': 'solid-wood',
    'has_grain': true,
  },
  'length_mm': 457,
  'width_mm': 152,
  'thickness_mm': 51,
  'grade': 'B',
  'colour': null,
  'finish': null,
  'price': 180,
  'quantity': 8,
  'in_stock': true,
  'delivery_available': true,
  'image': _image(id),
  'seller': {'id': 3, 'business_name': 'Multan Timber Yard', 'city': 'Multan'},
  'distance_km': 2.4,
  'published_at': '2026-11-01T10:00:00Z',
};

Map<String, Object?> listingDetail(int id) => {
  ...listingCard(id, 'Fir Wood Offcuts'),
  'description': 'A lot of eight fir offcuts.',
  'status': 'active',
  'weight_kg': 1.2,
  'images': [_image(id)],
  'seller': {
    'id': 3,
    'business_name': 'Multan Timber Yard',
    'city': 'Multan',
    'offers_delivery': true,
    'delivery_radius_km': 10,
    'delivery_base_fee': 200,
    'delivery_fee_per_km': 20,
    'active_listings': 4,
    'member_since': '2025-01-01T00:00:00Z',
  },
  'origin': 'buyer_pin',
  'distance_note': 'Straight-line distance; the road distance is longer (O4).',
  'within_delivery_radius': true,
  'is_own': false,
};

Map<String, Object?> productCard(int id, String title) => {
  'id': id,
  'title': title,
  'category': categories.first,
  'price': 8500,
  'quantity': 1,
  'in_stock': true,
  'length_mm': 1200,
  'width_mm': 350,
  'height_mm': 450,
  'delivery_available': false,
  'rating_avg': 4.8,
  'rating_count': 12,
  'image': _image(100 + id),
  'craftsman': {
    'id': 9,
    'display_name': 'Ustad Rafiq',
    'city': 'Multan',
    'rating_avg': 4.8,
    'rating_count': 12,
  },
  'distance_km': null,
  'published_at': '2026-11-01T10:00:00Z',
  'reclaimed': true,
  'reclaimed_verified': true,
};

Map<String, Object?> craftsmanCard(int id, String name) => {
  'id': id,
  'display_name': name,
  'city': 'Multan',
  'years_experience': 14,
  'is_available': true,
  'skills': categories,
  'rating_avg': 4.8,
  'rating_count': 12,
  'distance_km': 2.4,
  'offers_delivery': true,
  'skill_match': 0,
  'labour_fee': null,
  'cover': null,
};

Map<String, Object?> page(List<Object?> items, {int? total}) => {
  'items': items,
  'total': total ?? items.length,
  'limit': 20,
  'offset': 0,
  'origin': null,
  'distance_note': null,
};

const deliveryEstimate = {
  'listing_id': 1,
  'product_id': null,
  'quantity': 1,
  'has_pin': true,
  'distance_km': 2.4,
  'weight_kg': 1.2,
  'longest_mm': 457,
  'transport_class': 'bike',
  'options': [
    {'method': 'pickup', 'available': true, 'fee': 0, 'reason': 'Free'},
    {'method': 'seller_delivery', 'available': true, 'fee': 250, 'reason': 'Inside the radius'},
    {
      'method': 'platform_arranged',
      'available': false,
      'fee': null,
      'reason': 'Platform transport is not offered for this item yet.',
    },
  ],
  'note': 'Estimates only.',
};

/// `GET /me/preferences` for a buyer who has not saved a location yet.
const buyerPreferences = {
  'spaces': <String>[],
  'styles': ['rustic'],
  'colours': <String>[],
  'categories': <String>[],
  'budget_min': null,
  'budget_max': null,
  'skill_level': null,
  'location': null,
};

Map<String, Object?> order(
  int id, {
  String status = 'placed',
  int quantity = 1,
  List<String>? actions,
}) => {
  'id': id,
  'group_id': 1,
  'order_type': 'material',
  'status': status,
  'delivery_status': 'pending',
  'my_role': 'buyer',
  'provider': {'kind': 'seller', 'id': 3, 'name': 'Multan Timber Yard', 'city': 'Multan'},
  'buyer_id': 7,
  'payer_id': 7,
  'job_id': null,
  'delivery_method': 'seller_delivery',
  'suggested_fee': 250,
  'delivery_fee': 250,
  'is_arranged': false,
  'transport_class': null,
  'transport': null,
  'ship_to_location': null,
  'ship_to_address': 'House 4, Gulgasht',
  'distance_km': 2.4,
  'weight_kg': 1.2,
  'items_total': 180 * quantity,
  'total': 180 * quantity + 250,
  'expires_at': '2026-12-07T10:00:00Z',
  'confirmed_at': null,
  'completed_at': null,
  'closed_at': null,
  'cancel_reason': null,
  'buyer_note': null,
  'dispute_until': null,
  'dispute': null,
  'created_at': '2026-12-04T10:00:00Z',
  'updated_at': '2026-12-04T10:00:00Z',
  'items': [
    {
      'id': 1,
      'listing_id': 1,
      'product_id': null,
      'title': 'Fir Wood Offcuts',
      'quantity': quantity,
      'unit_price': 180,
      'line_total': 180 * quantity,
      'length_mm': 457,
      'width_mm': 152,
      'thickness_mm': 51,
      'grade': 'B',
    },
  ],
  'history': [
    {
      'from_status': null,
      'to_status': status,
      'actor_type': 'buyer',
      'note': null,
      'created_at': '2026-12-04T10:00:00Z',
    },
  ],
  'contact': {
    'name': 'Multan Timber Yard',
    'phone': null,
    'phone_visible': false,
    'note': 'Phone numbers are shared once the order is confirmed (D4). Use chat until then.',
  },
  'actions': actions ?? ['cancel'],
};
