import 'plan_fixtures.dart';

/// An approved craftsman (profile 4), not a seller.
const craftsmanCapabilities = {
  'is_admin': false,
  'seller': {'profile_id': null, 'status': null, 'active': false},
  'craftsman': {'profile_id': 4, 'status': 'approved', 'active': true},
  'features': {
    'list_material': {'allowed': false, 'reason': 'Activate a seller profile to unlock this.'},
    'manage_craft': {'allowed': true, 'reason': null},
  },
  'activity_chips': ['buying', 'crafting'],
  'studio_chips': ['craft'],
};

/// The bench request as the invited craftsman sees it: only their invitation.
Map<String, Object?> invitedRequest(
  int id, {
  String invitationStatus = 'requested',
  String status = 'open',
  int? jobId,
}) {
  final base = quoteRequest(id, status: status, quoted: false);
  final invitation = {
    ...(base['invitations']! as List).first as Map<String, Object?>,
    'status': invitationStatus,
    'quote': invitationStatus == 'quoted' || invitationStatus == 'accepted' ? quote(601) : null,
    'actions': [
      if (status == 'open' && invitationStatus == 'requested') ...['quote', 'decline'],
      if (status == 'open' && invitationStatus == 'quoted') 'quote',
    ],
  };
  return {
    ...base,
    'my_role': 'craftsman',
    'invitations': [invitation],
    'actions': <String>[],
    'job_id': jobId,
  };
}

/// A public job this craftsman has not quoted yet, as `GET /requests/{id}` shows it.
Map<String, Object?> publicJobRequest(int id) => {
  ...quoteRequest(id, quoted: false),
  'visibility': 'open',
  'open_until': '2099-01-01T00:00:00Z',
  'quote_count': 2,
  'accepting_quotes': true,
  'my_role': 'craftsman',
  'invitations': <Object>[],
  'actions': ['quote', 'hide'],
};

/// One job board entry (`OpenJobOut`).
Map<String, Object?> openJob(int id, {bool matches = true}) => {
  'id': id,
  'request_type': 'template',
  'title': 'Oak Study Desk',
  'description': null,
  'template': {'id': 1, 'slug': 'study-desk', 'title': 'Study Desk'},
  'material_mode': 'craftsman_sources',
  'budget': 15000,
  'distance_km': 3.2,
  'delivery_area': 'Gulgasht Colony',
  'customer_name': 'Sara Malik',
  'image_url': null,
  'quote_count': 2,
  'open_until': '2099-01-01T00:00:00Z',
  'matches_services': matches,
  'created_at': '2026-12-04T09:00:00Z',
};

const quoteDraft = {
  'labour_fee': 6000,
  'labour_note': 'Your rate for Reclaimed Wood Bench × 1.',
  'materials': [
    {
      'part_key': 'boards',
      'description': 'Reclaimed Timber',
      'source': 'marketplace',
      'listing_id': 2,
      'quantity': 2,
      'amount': 500,
    },
    {
      'part_key': 'legs',
      'description': 'Support stock',
      'source': 'craftsman',
      'listing_id': null,
      'quantity': 1,
      'amount': 800,
    },
  ],
  'extras': [
    {'description': 'Screws and glue', 'quantity': 1, 'amount': 200},
  ],
  'leg2_method': 'collect',
  'delivery_fee': 0,
  'delivery_note': 'Your delivery rate for 4 km.',
  'valid_hours': 72,
  'plan': null,
};

Map<String, Object?> job(int id, {String status = 'in_progress', List<String>? actions}) => {
  'id': id,
  'request_id': 77,
  'quote_id': 601,
  'title': 'Reclaimed Wood Bench',
  'status': status,
  'my_role': 'craftsman',
  'agreed_total': 8500,
  'labour_fee': 7000,
  'material_estimate': 1500,
  'delivery_fee': 0,
  'timeline_days': 6,
  'leg2_method': 'collect',
  'offcut_relist_consent': false,
  'advance_amount': 0,
  'advance_received': false,
  'final_received': false,
  'plan_id': null,
  'plan': null,
  'customer': {'user_id': 7, 'name': 'Hamza Ali', 'phone': '03001112222'},
  'craftsman': {
    'user_id': 20,
    'name': 'Ustad Rafiq',
    'phone': '03009998888',
    'craftsman_id': 4,
    'location': null,
    'address': null,
    'city': 'Multan',
  },
  'orders': <Object>[],
  'failed_order_ids': <int>[],
  'paid_total': 2000,
  'payments': [
    {
      'id': 1,
      'kind': 'advance',
      'amount': 2000,
      'recorded_by': 20,
      'received_at': '2026-12-04T12:00:00Z',
      'note': null,
    },
  ],
  'settlement': null,
  'handovers': <Object>[],
  'dispute': null,
  'agreed_date': '2026-12-12',
  'started_at': '2026-12-04T12:00:00Z',
  'ready_at': null,
  'completed_at': null,
  'closed_at': null,
  'actions': actions ?? (status == 'in_progress' ? ['ready', 'cancel', 'record_payment'] : []),
  'history': [
    {
      'from_status': null,
      'to_status': 'accepted',
      'actor_type': 'customer',
      'note': null,
      'created_at': '2026-12-04T11:00:00Z',
    },
  ],
  'created_at': '2026-12-04T11:00:00Z',
  'updated_at': '2026-12-04T12:00:00Z',
};

const services = {
  'services': [
    {
      'id': 1,
      'title': 'Furniture',
      'description': 'Benches and tables from reclaimed timber.',
      'category_id': 1,
      'service_type': 'workshop',
      'base_price': 5000,
      'is_active': true,
    },
  ],
};

Map<String, Object?> portfolioItem(int id, String title, {String status = 'approved'}) => {
  'id': id,
  'title': title,
  'description': null,
  'category': {'id': 1, 'slug': 'furniture', 'name': 'Furniture'},
  'status': status,
  'rejection_reason': null,
  'reviewed_at': null,
  'created_at': '2026-12-01T10:00:00Z',
  'updated_at': '2026-12-01T10:00:00Z',
  'images': <Object>[],
};

Map<String, Object?> craftsmanProduct(int id, String title, {String status = 'active'}) => {
  'id': id,
  'craftsman_id': 4,
  'category': {'id': 1, 'slug': 'furniture', 'name': 'Furniture'},
  'title': title,
  'description': 'Solid deodar with a dark finish.',
  'price': 8500,
  'quantity': 2,
  'length_mm': 1200,
  'width_mm': 350,
  'height_mm': 450,
  'weight_kg': null,
  'delivery_available': false,
  'location': null,
  'status': status,
  'rejection_reason': null,
  'submitted_at': null,
  'reviewed_at': null,
  'published_at': null,
  'created_at': '2026-12-01T10:00:00Z',
  'updated_at': '2026-12-01T10:00:00Z',
  'images': <Object>[],
  'missing_for_submit': <String>[],
  'allowed_actions': switch (status) {
    'active' => ['edit', 'add_image', 'archive', 'mark_sold_out', 'restock'],
    'draft' => ['edit', 'add_image', 'submit'],
    _ => <String>[],
  },
  'reclaimed': null,
};
