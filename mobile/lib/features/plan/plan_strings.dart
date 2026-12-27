import '../../core/utils/formatters.dart';

/// Copy for the Plan tab and the project flow.
abstract final class PlanStrings {
  // Plan Home.
  static const searchHint = 'Search project ideas...';
  static const startTitle = 'Start a New Plan';
  static const startBody = 'Pick a project idea and see which reclaimed materials can work for it.';
  static const startPlanning = 'Start Planning';
  static const myProjects = 'My Projects';
  static const all = 'All';
  static const ideasForYou = 'Project Ideas for You';
  static const quickToMake = 'Quick to Make';
  static const continueLabel = 'Continue';
  static const viewQuotes = 'View Quotes';
  static const noProjectsTitle = 'No projects yet';
  static const noProjectsBody =
      'Plan a project to check which reclaimed materials fit. It will appear here.';
  static const noMatchingProjects = 'No projects in this group yet.';

  static String matchLine(int matched, int missing) {
    if (matched == 0 && missing == 0) return 'Material match not checked';
    final found = Formats.count(matched, 'matching material');
    return missing == 0 ? found : '$found · $missing missing';
  }

  // Browse.
  static const browseTitle = 'Project Ideas';
  static const noResultsTitle = 'No projects found';
  static const noResultsBody = 'Try other words or another category.';

  // Project Details.
  static const dimensions = 'Dimensions';
  static const customize = 'Customize';
  static const materialsRequired = 'Materials Required';
  static const steps = 'How It\'s Made';
  static const extras = 'Also Needed';
  static const extrasNote = 'Hardware and finishes are bought elsewhere.';
  static const checkAvailability = 'Check Material Availability';
  static const illustration = 'Illustration';
  static const safety = 'Safety';

  static String hours(double? h) {
    if (h == null) return '';
    final whole = h == h.roundToDouble();
    final text = whole ? h.toInt().toString() : h.toStringAsFixed(1);
    return '$text ${h == 1 ? 'hr' : 'hrs'}';
  }

  /// Sizes in centimetres in the project's order, e.g. "80 × 48 × 36 cm".
  static String sizes(Map<String, int> params) {
    if (params.isEmpty) return 'Standard size';
    String cm(int mm) {
      final v = mm / 10;
      return v == v.roundToDouble() ? v.toInt().toString() : v.toStringAsFixed(1);
    }

    return '${params.values.map(cm).join(' × ')} cm';
  }

  static String part(int count, String name) => count > 1 ? '$name × $count' : name;

  // Customize sheet.
  static const customizeTitle = 'Customize Size';
  static const customizeBody = 'Sizes snap to the steps the project allows.';
  static const quantity = 'How many';
  static const reset = 'Reset';
  static const apply = 'Apply';

  // Material Matching.
  static const matchingTitle = 'Material Matching';
  static const matchingNote =
      'A match must meet the cut lengths, cross section and required quantity.';
  static const requiredMaterials = 'Required materials';
  static const matchingListings = 'Matching marketplace listings';
  static const missingTitle = 'Missing materials and alternatives';
  static const alsoNeeded = 'Also needed';
  static const estimatedCost = 'Estimated material cost';
  static const estimatedCostNote =
      'Matched listings only. Excludes missing materials, extras, '
      'delivery and labour.';
  static const totalEstimate = 'Estimated project total';
  static const totalEstimateNote =
      'Listings, new materials and extras, with delivery estimated to '
      'your saved location.';
  static const noDestinationNote =
      'Listings, new materials and extras. Delivery is not included until you add your '
      'location above.';
  static const addLocation = 'Add your location';
  static const addLocationBody =
      'Set where the materials should go, and delivery is added to the project total.';
  static const addJobLocationBody =
      'A public job goes to craftsmen near you, so it needs your location.';
  static const addRequestLocationBody = 'Craftsmen use it to work out delivery to you.';
  static const jobLocationRequired = 'Add your location to post the job.';
  static const changeLocation = 'Change';
  static String deliverTo(String place) => 'Delivery to: $place';
  static const continueToOptions = 'Continue to Creation Options';
  static const checking = 'Checking marketplace listings...';
  static const noListings = 'No marketplace listing fits these sizes yet.';
  static const buyNew = 'Buy new';

  static String forParts(List<String> parts) => 'For ${parts.join(', ')}';
  static String units(int units, String unit) => '$units × $unit';
  static String lots(int units, int available) => 'Needs $units of $available';

  // Choose What to Do Next.
  static const nextTitle = 'Choose What to Do Next';
  static const makeItTitle = 'I\'ll Make It Myself';
  static const makeItBody = 'Browse and purchase the required materials yourself.';
  static const selectMaterials = 'Select Materials';
  static const getItMadeTitle = 'Get It Made';
  static const getItMadeBody =
      'Post it as a public job for craftsmen near you to quote, or choose up to 3 craftsmen '
      'yourself.';
  static const getItMadeNote =
      'Craftsmen can discuss alternatives, but sourcing is not guaranteed.';
  static const postPublicJob = 'Post a Public Job';
  static const chooseCraftsmen = 'Choose Craftsmen';

  // Public job on the request form.
  static const whoCanQuote = 'Who can quote';
  static const publicJobTitle = 'Public job';
  static const publicJobBody =
      'Approved craftsmen near your delivery location see this job on their job board and can '
      'send you a quote. It stays up for 7 days or until 10 craftsmen have quoted. You compare '
      'the quotes and accept the one you like.';
  static const chooseInstead = 'Choose craftsmen instead';
  static const postJob = 'Post Job';
  static const jobPosted = 'Job posted. Craftsmen nearby can now quote.';
  static const publicFootnote =
      'Your phone number stays private; craftsmen reach you through Chat. Posting a job does not '
      'hire anyone.';
  static const savedToProjects = 'Saved to My Projects';

  // Material Selection.
  static const selectionTitle = 'Material Selection';
  static const select = 'Select';
  static const selected = 'Selected';
  static const available = 'Available';
  static const missing = 'Missing';
  static const missingMaterials = 'Missing materials';
  static const missingBody = 'No listing meets the current size and quantity requirements.';
  static const continueAnyway = 'You can continue with the materials you choose.';
  static const reviewSelected = 'Review Selected Items';

  static String lotsSelected(int n) => '${Formats.count(n, 'lot')} selected';
  static String condition(String grade) => 'Condition: $grade';

  // Craftsman Discovery.
  static const craftsmenTitle = 'Find Craftsmen';
  static const searchCraftsmen = 'Search craftsmen...';
  static const relevantCraftsmen = 'Relevant craftsmen';
  static const viewProfile = 'View Profile';
  static const continueToRequest = 'Continue to Project Request';
  static const noCraftsmenTitle = 'No craftsmen found';
  static const noCraftsmenBody = 'Try other words, or check back as more craftsmen join.';
  static const maxReached = 'You can invite up to 3 craftsmen.';
  static const busy = 'Not taking work';

  static String chosen(int n) => '$n of 3 selected';
  static String rate(int fee) => 'Labour ${Formats.money(fee)}';

  // Project Request.
  static const requestTitle = 'Project Request';
  static const customizedDimensions = 'Customized dimensions';
  static const edit = 'Edit';
  static const selectedCraftsmen = 'Selected craftsmen';
  static const addMore = 'Add more';
  static const selectAtLeastOne = 'Select at least one craftsman to request a quote.';
  static const materialAvailability = 'Material availability';
  static const discussAlternatives =
      'Craftsmen can discuss alternatives. Sourcing is not guaranteed.';
  static const materials = 'Who provides the materials?';
  static const budget = 'Budget (optional)';
  static const budgetHint = 'e.g. 9000';
  static const deliveryAddress = 'Delivery address (optional)';
  static const deliveryAddressHint = 'Where the finished piece goes';
  static const notes = 'Notes (optional)';
  static const notesHint = 'Add details for the craftsmen.';
  static const referenceImages = 'Reference images (optional)';
  static const addPhoto = 'Add Reference Image';
  static const requestFootnote =
      'Each selected craftsman receives a separate invitation. '
      'Sending a request does not hire anyone.';
  static const sendRequest = 'Send Quote Request';
  static const photosFailed = 'The request was sent, but some photos could not be uploaded.';
  static const budgetInvalid = 'Enter a whole number of rupees';

  static String availableLine(String names) => 'Available: $names';
  static String missingLine(String names) => 'Missing: $names';

  // Quote Comparison.
  static const quotesTitle = 'Quote Comparison';
  static String publicJobStatus(int quotes, DateTime? until, bool accepting) {
    final count = quotes == 1 ? '1 quote' : '$quotes quotes';
    if (!accepting || until == null) return 'Public job · $count · no longer taking quotes';
    final left = until.difference(DateTime.now());
    final when = left.inDays >= 1
        ? 'closes in ${left.inDays} ${left.inDays == 1 ? 'day' : 'days'}'
        : left.inHours >= 1
        ? 'closes in ${left.inHours} h'
        : 'closes soon';
    return 'Public job · $count · $when';
  }

  static const waitingTitle = 'Waiting for craftsmen near you';
  static const waitingBody =
      'Your job is on the job board of craftsmen near your delivery location. Quotes appear '
      'here as they come in, and we notify you of each one.';
  static const responses = 'Craftsman responses';
  static const quotedPrice = 'Quoted price';
  static const completion = 'Estimated completion';
  static const viewQuote = 'View Quote Details';
  static const chooseQuote = 'Choose This Quote';
  static const awaiting = 'Awaiting response';
  static const declined = 'Declined';
  static const expired = 'Expired';
  static const chooseAnyTime = 'You can choose a quote without waiting for all responses.';
  static const confirmTitle = 'Choose this quote?';
  static const confirmCancel = 'Not yet';
  static const acceptedTitle = 'Quote accepted';
  static const acceptedBody =
      'The job has started. Arrange the details with your craftsman in Chat; the other craftsmen '
      'have been told.';
  static const acceptedAction = 'Done';
  static const cancelRequest = 'Cancel Request';
  static const cancelTitle = 'Cancel this request?';
  static const cancelBody = 'The invited craftsmen will be told. You can send a new one later.';
  static const keepRequest = 'Keep Request';
  static const requestSent = 'Quote request sent';
  static const labour = 'Labour';
  static const materialEstimate = 'Materials';
  static const delivery = 'Delivery';
  static const total = 'Total';
  static const collect = 'You collect the finished piece';
  static const delivered = 'Craftsman delivers the finished piece';
  static const notIncluded = 'not in total';

  static String confirmBody(String name, int total) =>
      'You\'ll go ahead with $name for ${Formats.money(total)}. The other invitations close.';
  static String days(int n) => Formats.count(n, 'day');
  static String validUntil(DateTime when) => 'Valid until ${Formats.dateTime(when.toLocal())}';
  static String respondBy(DateTime when) => 'Respond by ${Formats.dateTime(when.toLocal())}';

  static String requestStatus(String status) => switch (status) {
    'open' => 'Waiting for quotes',
    'accepted' => 'Quote accepted',
    'cancelled' => 'Cancelled',
    'expired' => 'Expired',
    _ => 'Closed',
  };
}
