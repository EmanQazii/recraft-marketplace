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
