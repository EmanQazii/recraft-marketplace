/// `GET /sellers/me/insights` or `/craftsmen/me/insights`, for 1 to 3 June 2026.
Map<String, Object?> insightsReport(String key) {
  final seller = key == 'seller';
  return {
    'key': key,
    'title': seller ? 'Seller insights' : 'Craftsman insights',
    'description': 'Your numbers.',
    'period': {
      'start': '2026-06-01',
      'end': '2026-06-03',
      'days': 3,
      'previous_start': '2026-05-29',
      'previous_end': '2026-05-31',
      'interval': 'day',
    },
    'generated_at': '2026-06-03T10:00:00Z',
    'metrics': [
      {'key': 'earnings', 'label': 'Your earnings', 'value': 1800, 'previous': 1200, 'unit': 'rs'},
      {
        'key': 'commission',
        'label': 'Commission',
        'value': 200,
        'previous': 100,
        'unit': 'rs',
        'hint': 'Owed to ReCraft',
      },
      {'key': 'completed', 'label': 'Completed sales', 'value': 2, 'previous': 2, 'unit': 'count'},
      {
        'key': 'waiting',
        'label': 'Waiting for you',
        'value': 1,
        'previous': null,
        'compared': false,
        'unit': 'count',
      },
    ],
    'series': [
      {
        'key': 'money',
        'title': 'Earnings by day',
        'unit': 'rs',
        'lines': [
          {'key': 'earnings', 'label': 'Earnings'},
        ],
        'points': [
          {
            'bucket': '2026-06-01',
            'values': {'earnings': 0},
          },
          {
            'bucket': '2026-06-02',
            'values': {'earnings': 1800},
          },
          {
            'bucket': '2026-06-03',
            'values': {'earnings': 0},
          },
        ],
      },
    ],
    'tables': [
      {
        'key': 'statement',
        'title': 'Statement',
        'columns': <Object>[],
        'rows': [
          seller
              ? {
                  'completed': '2026-06-02',
                  'order': 'Order #601',
                  'items': 'Fir Wood Offcuts',
                  'earnings': 1800,
                }
              : {
                  'completed': '2026-06-02',
                  'sale': 'Job #88',
                  'what': 'Reclaimed Wood Bench',
                  'earnings': 1800,
                },
        ],
      },
      {
        'key': seller ? 'best' : 'products',
        'title': 'Best',
        'columns': <Object>[],
        'rows': [
          {'title': 'Teak Planks', 'orders': 1, 'pieces': 3, 'value': 2000},
        ],
      },
      if (!seller)
        {
          'key': 'to_collect',
          'title': 'To collect',
          'columns': <Object>[],
          'rows': [
            {'job': 'Job #90', 'what': 'Teak Shelf', 'status': 'In progress', 'owed': 4500},
          ],
        },
    ],
    'notes': ['Earnings are what buyers paid, less commission.'],
  };
}
