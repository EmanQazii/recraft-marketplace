import '../../core/utils/formatters.dart';
import 'domain/search_query.dart';

/// Copy for Figma group 02 "Explore".
abstract final class ExploreStrings {
  static String searchHint(ExploreKind kind) => switch (kind) {
    ExploreKind.materials => 'Search materials…',
    ExploreKind.products => 'Search products…',
    ExploreKind.craftsmen => 'Search craftsmen…',
  };

  static String categoriesTitle(ExploreKind kind) => switch (kind) {
    ExploreKind.materials => 'Material Categories',
    ExploreKind.products => 'Product Categories',
    ExploreKind.craftsmen => 'Craftsman Categories',
  };

  static String recentTitle(ExploreKind kind) => switch (kind) {
    ExploreKind.materials => 'Recently Added Materials',
    ExploreKind.products => 'Recently Added Products',
    ExploreKind.craftsmen => 'Recommended Craftsmen',
  };

  static String allTitle(ExploreKind kind) => switch (kind) {
    ExploreKind.materials => 'All Materials',
    ExploreKind.products => 'Top Rated Products',
    ExploreKind.craftsmen => 'Top Rated Craftsmen',
  };

  static String count(ExploreKind kind, int n) => switch (kind) {
    ExploreKind.materials => Formats.count(n, 'material'),
    ExploreKind.products => Formats.count(n, 'product'),
    ExploreKind.craftsmen => Formats.count(n, 'craftsman', 'craftsmen'),
  };

  static const all = 'All';
  static const searchTitle = 'Search';
  static const sort = 'Sort';
  static const filter = 'Filter';
  static const sortBy = 'Sort by';
  static const filters = 'Filters';
  static const reset = 'Reset';
  static const showResults = 'Show Results';
  static const seeAll = 'See all';

  static const emptyTitle = 'Nothing here yet';
  static const emptyBody = 'Try another category, fewer filters or different words.';
  static const clearFilters = 'Clear filters';
  static const loadFailed = 'Could not load this right now.';
  static const retry = 'Try again';

  // Filter sections.
  static const price = 'Price';
  static const condition = 'Condition';
  static const availability = 'Availability';
  static const deliveryOnly = 'Delivery available';
  static const includeSoldOut = 'Include sold out';
  static const reclaimedOnly = 'Made from reclaimed material';
  static const rating = 'Rating';
  static const anyRating = 'Any rating';
  static String ratingAtLeast(double r) => '${Formats.rating(r)}+ stars';
  static const availableOnly = 'Taking work now';

  // Cards and details.
  static String perPiece(int price) => '${Formats.money(price)} / piece';
  static String pieces(int n) => Formats.count(n, 'piece');
  static String available(int n) => '${pieces(n)} available';
  static const soldOut = 'Sold out';
  static String inStock(int n) => '$n in stock';
  static String lastFew(int n) => 'Last $n';
  static const perUnit = '/ piece';
  static const lengthShort = 'Length';
  static const widthShort = 'Width';
  static const thickShort = 'Thick';
  static const reclaimedShort = 'Reclaimed';
  static String madeBy(String name, String? city) =>
      city == null ? 'Made by $name' : 'Made by $name in $city';
  static String skillYears(String skill, int? years) =>
      years == null ? skill : '$skill, ${Formats.count(years, 'year')}';
  static String reviewCount(int n) => '(${Formats.count(n, 'review')})';
  static const delivers = 'Delivers';
  static String photoCount(int at, int of) => '$at of $of';
  static const fromYou = 'from you';
  static String skillIn(String skill, String? city) => city == null ? skill : '$skill in $city';
  static const locationNotListed = 'Location not listed';
  static const viewProfile = 'View profile';
  static const materialDetails = 'Material Details';
  static const productDetails = 'Product Details';
  static const description = 'Description';
  static const seller = 'Seller';
  static const sellerReviews = 'Seller reviews';
  static const maker = 'Maker';
  static const moreLikeThis = 'More Like This';
  static const dimensions = 'Dimensions';
  static const quantity = 'Quantity';
  static const type = 'Type';
  static const category = 'Category';
  static const colour = 'Colour';
  static const finish = 'Finish';
  static const weight = 'Weight';
  static const delivery = 'Delivery';
  static const deliveryYes = 'Available';
  static const deliveryNo = 'Pickup only';
  static const deliversToYou = 'Delivers to your area';
  static const material = 'Material';
  static const reclaimed = 'Reclaimed material';
  static const reclaimedVerified = 'Reclaimed material · verified';
  static const reclaimedVerifiedShort = 'Verified reclaimed';
  static const notListed = 'Not listed';
  static const yourListing = 'This is your listing';
  static const contactSeller = 'Contact Seller';
  static const addToItems = 'Add to Items';
  static const viewItems = 'View Selected Items';
  static const contactMaker = 'Contact Maker';
  static const requestProduct = 'Request Product';
  static const contactCraftsman = 'Contact Craftsman';
  static const requestQuote = 'Request Quote';
  static const yourProfile = 'Your public profile, as customers see it';
  static const chat = 'Chat';
  static const purchaseRequests = 'Purchase requests';
  static const quoteRequests = 'Quote requests';

  // Craftsman profile.
  static const experience = 'Experience';
  static String years(int n) => Formats.count(n, 'year');
  static const reviews = 'Reviews';
  static const noReviews = 'No reviews yet';
  static const about = 'About';
  static const specializations = 'Specializations';
  static const services = 'Services';
  static const portfolio = 'Portfolio';
  static const availableNow = 'Taking work';
  static const busy = 'Busy right now';
  static String from(int price) => 'from ${Formats.money(price)}';
}
