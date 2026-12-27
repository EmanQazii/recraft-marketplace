import '../../features/account/domain/capabilities.dart';

/// Route paths. Navigate with these constants, never string literals.
abstract final class AppRoutes {
  static const splash = '/';
  static const welcome = '/welcome';
  static const login = '/login';
  static const register = '/register';

  static const onboarding = '/onboarding';
  static const onboardingInterests = '/onboarding/interests';
  static const onboardingFocus = '/onboarding/focus';

  /// Resolves to the user's starting tab (see `AppTab.startFor`).
  static const home = '/home';

  // The five tabs of the shell.
  static const explore = '/explore';
  static const plan = '/plan';
  static const activity = '/activity';
  static const chat = '/chat';
  static const studio = '/studio';

  /// Profile & Settings, above the shell.
  static const account = '/account';

  // Explore, above the shell (the pages have their own bottom actions).
  static const search = '/search';
  static const listingPattern = '/materials/:id';
  static const productPattern = '/products/:id';
  static const craftsmanPattern = '/craftsmen/:id';
  static String listing(int id) => '/materials/$id';
  static String product(int id) => '/products/$id';
  static String craftsman(int id) => '/craftsmen/$id';

  // Purchasing.
  static const selectedItems = '/items';
  static const purchaseRequest = '/items/request';
  static const requestSubmitted = '/items/submitted';
  static const orders = '/orders';
  static const orderPattern = '/orders/:id';
  static String order(int id) => '/orders/$id';
  static const toReview = '/reviews/to-write';

  // Plan: browsing project ideas, one project, the planning flow and quotes.
  static const projects = '/projects';
  static const projectPattern = '/projects/:slug';
  static String project(String slug) => '/projects/$slug';

  /// Prefix of the planning flow's screens.
  static const planning = '/planning';
  static const materialMatching = '/planning/match';
  static const nextStep = '/planning/next';
  static const materialSelection = '/planning/materials';
  static const craftsmanDiscovery = '/planning/craftsmen';
  static const projectRequest = '/planning/request';
  static const quoteRequestPattern = '/quote-requests/:id';
  static String quoteRequest(int id) => '/quote-requests/$id';

  // Seller Workspace (Studio). Flat routes: each screen is its own page.
  static const seller = '/seller';
  static const sellerListings = '/seller/listings';
  static const newListing = '/seller/listings/new';
  static const editListingPattern = '/seller/listings/:id/edit';
  static String editListing(int id) => '/seller/listings/$id/edit';
  static const sellerRequests = '/seller/requests';
  static const sellerRequestPattern = '/seller/requests/:id';
  static String sellerRequest(int id) => '/seller/requests/$id';
  static const sellerInsights = '/seller/insights';

  // Craftsman Workspace (Studio). "/workshop" keeps it apart from public "/craftsmen/:id".
  static const workshop = '/workshop';
  static const workshopRequests = '/workshop/requests';
  static const workshopRequestPattern = '/workshop/requests/:id';
  static String workshopRequest(int id) => '/workshop/requests/$id';
  static const quoteFormPattern = '/workshop/requests/:id/quote';
  static String quoteForm(int id) => '/workshop/requests/$id/quote';
  static const workshopJobs = '/workshop/jobs';
  static const workshopJobPattern = '/workshop/jobs/:id';
  static String workshopJob(int id) => '/workshop/jobs/$id';
  static const workshopServices = '/workshop/services';
  static const workshopPortfolio = '/workshop/portfolio';
  static const workshopProducts = '/workshop/products';
  static const newProduct = '/workshop/products/new';
  static const editProductPattern = '/workshop/products/:id/edit';
  static String editProduct(int id) => '/workshop/products/$id/edit';
  static const workshopInsights = '/workshop/insights';

  // Provider application (Studio).
  static const apply = '/apply';
  static String applyFor(ProfileKind kind) => '/apply?role=${kind.name}';
  static const applicationSubmitted = '/apply/submitted';
  static const applications = '/applications';

  /// Changes an approved seller's pickup point or a craftsman's workshop.
  static const providerLocationPattern = '/account/location/:kind';
  static String providerLocation(ProfileKind kind) => '/account/location/${kind.name}';

  // Account & communication.
  static const notifications = '/notifications';
  static const saved = '/saved';
  static const conversationPattern = '/conversations/:id';
  static String conversation(int id) => '/conversations/$id';

  /// Open to signed-out users. Every other route except the splash needs a session.
  static const public = {welcome, login, register};

  /// Needs a session and finished onboarding.
  static bool isInApp(String location) =>
      location == home ||
      location == account ||
      location == search ||
      location.startsWith(selectedItems) ||
      location.startsWith(orders) ||
      location == toReview ||
      [projects, planning, '/quote-requests/'].any(location.startsWith) ||
      location == seller ||
      location == workshop ||
      location.startsWith('$workshop/') ||
      location.startsWith('$seller/') ||
      location.startsWith(apply) ||
      location == applications ||
      location == notifications ||
      location == saved ||
      location.startsWith('/conversations/') ||
      ['/materials/', '/products/', '/craftsmen/'].any(location.startsWith) ||
      [explore, plan, activity, chat, studio].any(location.startsWith);
}
