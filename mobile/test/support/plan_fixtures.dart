// Backend-shaped JSON for the Plan tab: projects, plans and quote requests.

import 'explore_fixtures.dart';

const benchSlug = 'reclaimed-bench';

Map<String, Object?> projectCard(
  int id,
  String slug,
  String title, {
  String difficulty = 'medium',
  double hours = 3.5,
  String? verdict,
}) => {
  'id': id,
  'slug': slug,
  'title': title,
  'category': {'id': 1, 'slug': 'furniture', 'name': 'Furniture'},
  'difficulty': difficulty,
  'est_hours': hours,
  'tags': ['bench'],
  'cover_image_url': null,
  'cover_is_illustration': false,
  'part_count': 2,
  'verdict': ?verdict,
  if (verdict != null) 'total_cost': 1800,
};

Map<String, Object?> projectDetail() => {
  ...projectCard(1, benchSlug, 'Reclaimed Wood Bench'),
  'description': 'A straightforward reclaimed-wood bench for an entryway.',
  'safety_note': 'Wear eye protection when cutting.',
  'parameters': [
    {
      'key': 'L',
      'label': 'Length',
      'unit': 'mm',
      'min': 600,
      'default': 800,
      'max': 1200,
      'step': 50,
    },
    {
      'key': 'H',
      'label': 'Height',
      'unit': 'mm',
      'min': 300,
      'default': 450,
      'max': 500,
      'step': 10,
    },
  ],
  'parts': [
    {
      'key': 'top',
      'name': 'Primary boards',
      'material_category': 'solid-wood',
      'material_category_name': 'Solid wood',
      'allowed_material_types': <String>[],
      'thickness_mm': 25,
      'length_formula': 'L',
      'width_formula': '200',
      'quantity': 6,
      'grain_along_length': true,
      'min_condition': 'B',
      'default_length_mm': 800,
      'default_width_mm': 200,
    },
    {
      'key': 'legs',
      'name': 'Support stock',
      'material_category': 'solid-wood',
      'material_category_name': 'Solid wood',
      'allowed_material_types': <String>[],
      'thickness_mm': 50,
      'length_formula': 'H',
      'width_formula': '50',
      'quantity': 4,
      'grain_along_length': true,
      'min_condition': 'C',
      'default_length_mm': 450,
      'default_width_mm': 50,
    },
  ],
  'steps': ['Cut the boards.', 'Cut the legs.', 'Join the frame.', 'Sand and finish.'],
  'extras': [
    {
      'name': 'Wood glue',
      'quantity': 1,
      'notes': null,
      'unit': 'bottle',
      'est_unit_price': 450,
      'price_is_estimate': true,
    },
  ],
  'estimate_note': 'Prices of extras are estimates.',
};

/// A plan for the bench: boards from listing 2, the legs bought new.
Map<String, Object?> planResult({
  Map<String, Object?> params = const {'L': 800, 'H': 450},
  int quantity = 1,
}) => {
  'template_slug': benchSlug,
  'template_title': 'Reclaimed Wood Bench',
  'params': params,
  'quantity': quantity,
  'verdict': 'possible_with_extras',
  'over_budget': false,
  'budget': null,
  'destination': {
    'kind': 'saved_pin',
    'pin': {'lat': 30.2, 'lng': 71.5},
  },
  'reasons': ['Support stock is bought new.'],
  'problems': <Object>[],
  'sources': [
    {
      'listing_id': 2,
      'seller_id': 5,
      'seller_name': 'Multan Salvage',
      'title': 'Reclaimed Timber',
      'material_type': 'deodar',
      'thickness_mm': 38,
      'length_mm': 914,
      'width_mm': 203,
      'grade': 'A',
      'unit_price': 250,
      'units': 2,
      'units_available': 12,
      'cost': 500,
      'parts': [
        {'key': 'top', 'name': 'Primary boards', 'pieces': 6},
      ],
      'layout': {
        'strategy': 'rows',
        'usable_length_mm': 900,
        'usable_width_mm': 200,
        'utilisation': 0.8,
        'units': <Object>[],
      },
    },
  ],
  'missing': [
    {
      'baseline_key': 'pine-50',
      'name': 'Pine 50 × 50 mm',
      'unit': 'length',
      'unit_price': 300,
      'units': 1,
      'cost': 300,
      'parts': [
        {'key': 'legs', 'name': 'Support stock', 'pieces': 4},
      ],
      'price_is_estimate': true,
      'buy_elsewhere': true,
    },
  ],
  'extras': [
    {
      'name': 'Wood glue',
      'baseline_key': 'wood-glue',
      'quantity': 1,
      'unit_price': 450,
      'cost': 450,
      'price_is_estimate': true,
      'buy_elsewhere': true,
    },
  ],
  'deliveries': <Object>[],
  'costs': {
    'material': 500,
    'missing': 300,
    'extras': 450,
    'delivery': 150,
    'total': 1400,
    'per_unit': 1400,
  },
  'seller_count': 1,
  'listing_ids': [2],
  'plans_considered': 3,
  'strategies': ['rows'],
};

Map<String, Object?> savedPlan(int id, {Map<String, Object?>? params, int quantity = 1}) => {
  'id': id,
  'created_at': '2026-11-20T10:00:00Z',
  'plan': planResult(params: params ?? const {'L': 800, 'H': 450}, quantity: quantity),
};

Map<String, Object?> savedPlanCard(int id, {Map<String, Object?>? request}) => {
  'id': id,
  'created_at': '2026-11-20T10:00:00Z',
  'template_slug': benchSlug,
  'template_title': 'Reclaimed Wood Bench',
  'cover_image_url': null,
  'cover_is_illustration': false,
  'params': {'L': 800, 'H': 450},
  'quantity': 1,
  'verdict': 'possible_with_extras',
  'over_budget': false,
  'total_cost': 1400,
  'seller_count': 1,
  'matched_count': 1,
  'missing_count': 1,
  'request': request,
};

Map<String, Object?> quote(int id, {int total = 8500, int days = 6}) => {
  'id': id,
  'invitation_id': id,
  'version': 1,
  'status': 'active',
  'labour_fee': total - 1500,
  'material_estimate': 1500,
  'delivery_fee': 0,
  'total': total,
  'timeline_days': days,
  'valid_until': '2026-12-08T10:00:00Z',
  'leg2_method': 'collect',
  'offcut_relist_consent': false,
  'notes': 'Can use deodar for the legs.',
  'created_at': '2026-12-04T10:00:00Z',
  'lines': [
    {
      'id': 1,
      'line_type': 'material',
      'part_key': 'top',
      'description': 'Reclaimed Timber',
      'material_source': 'marketplace',
      'listing_id': 2,
      'quantity': 2,
      'amount': 1500,
      'in_total': true,
    },
    {
      'id': 2,
      'line_type': 'labour',
      'part_key': null,
      'description': 'Labour',
      'material_source': null,
      'listing_id': null,
      'quantity': 1,
      'amount': total - 1500,
      'in_total': true,
    },
  ],
};

Map<String, Object?> invitation(
  int id,
  int craftsmanId,
  String name, {
  Map<String, Object?>? withQuote,
  String status = 'requested',
}) => {
  'id': id,
  'craftsman': {
    'id': craftsmanId,
    'display_name': name,
    'city': 'Multan',
    'rating_avg': 4.8,
    'rating_count': 12,
  },
  'status': withQuote == null ? status : 'quoted',
  'expires_at': '2026-12-06T10:00:00Z',
  'responded_at': null,
  'decline_reason': null,
  'quote': withQuote,
  'versions': [?withQuote],
  'actions': [if (withQuote != null) 'accept'],
};

Map<String, Object?> quoteRequest(int id, {String status = 'open', bool quoted = true}) => {
  'id': id,
  'request_type': 'template',
  'status': status,
  'title': 'Reclaimed Wood Bench',
  'description': 'Dark finish please.',
  'sizes': null,
  'material_mode': 'craftsman_sources',
  'budget': null,
  'delivery_location': null,
  'delivery_address': null,
  'template': {'id': 1, 'slug': benchSlug, 'title': 'Reclaimed Wood Bench'},
  'plan_id': 32,
  'plan': planResult(),
  'images': <Object>[],
  'customer_name': 'Amina Khan',
  'my_role': 'customer',
  'invitations': [
    invitation(601, 9, 'Ustad Rafiq', withQuote: quoted && status == 'open' ? quote(601) : null),
    invitation(602, 10, 'Imran Qureshi'),
  ],
  'actions': [if (status == 'open') 'cancel'],
  'job_id': status == 'accepted' ? 88 : null,
  'contact_note': 'Phone numbers are shared once a quote is accepted.',
  'created_at': '2026-12-04T09:00:00Z',
  'updated_at': '2026-12-04T09:00:00Z',
};

/// `/projects/for-me` page.
Map<String, Object?> forMePage(List<Object?> items) => {
  ...page(items),
  'destination': {'kind': 'saved_pin'},
  'weights': {'savings': 0, 'preference': 1, 'availability': 1, 'distance': 1},
};
