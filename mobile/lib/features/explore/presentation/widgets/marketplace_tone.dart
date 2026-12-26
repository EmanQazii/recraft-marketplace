import '../../../../core/widgets/selection/choice_pill.dart';
import '../../domain/search_query.dart';

/// The chip colours of each marketplace: timber for materials, terracotta for products,
/// olive for craftsmen.
extension MarketplaceTone on ExploreKind {
  ChipTone get chipTone => switch (this) {
    ExploreKind.materials => ChipTone.timber,
    ExploreKind.products => ChipTone.terracotta,
    ExploreKind.craftsmen => ChipTone.olive,
  };
}
