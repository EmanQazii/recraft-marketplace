import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/insights_repository.dart';
import '../domain/insights.dart';

/// The provider's insights for one period choice.
final insightsProvider = FutureProvider.autoDispose.family<Insights, (InsightsRole, InsightsRange)>(
  (ref, key) => ref.watch(insightsRepositoryProvider).load(key.$1, key.$2),
);
