import '../../core/utils/formatters.dart';

/// Copy for the Craftsman Workspace (Figma group 06).
abstract final class WorkshopStrings {
  // Workspace.
  static const workspaceTitle = 'Craftsman Workspace';
  static const overview = 'Overview';
  static const newRequests = 'New Requests';
  static const activeJobs = 'Active Jobs';
  static const quickActions = 'Quick Actions';
  static const manageServices = 'Manage Services';
  static const myPortfolio = 'My Portfolio';
  static const myProducts = 'My Products';
  static const addProduct = 'Add Product';
  static const newQuoteRequests = 'New Quote Requests';
  static const viewAll = 'View all';
  static const publicProfile = 'View My Public Profile';
  static const noNewRequestsTitle = 'No new requests';
  static const noNewRequestsBody = 'When a buyer invites you to quote, the request appears here.';
  static const noJobsTitle = 'No active jobs';
  static const noJobsBody = 'Jobs start when a buyer chooses your quote.';
  static const suspended =
      'Your craftsman profile is suspended. You can finish open jobs, but not quote or add work.';

  // Requests.
  static const requestsTitle = 'Project Requests';
  static const viewRequest = 'View Request';
  static String buyer(String name) => 'Buyer: $name';
  static String received(DateTime when) => 'Received ${Formats.shortDate(when)}';
  static const availability = 'Material availability';
  static const noRequestsHere = 'Nothing here';
  static const noRequestsHereBody = 'No requests in this view.';

  // Job board (public jobs).
  static const jobBoard = 'Job board';
  static const noBoardJobsTitle = 'No public jobs near you';
  static const noBoardJobsBody =
      'When a buyer near your workshop posts a job, it shows here and we notify you.';
  static String kmAway(double km) => '${km < 10 ? km.toStringAsFixed(1) : km.round()} km away';
  static String quotesSoFar(int n) => n == 0
      ? 'No quotes yet'
      : n == 1
      ? '1 quote so far'
      : '$n quotes so far';
  static String posted(DateTime when) {
    final ago = DateTime.now().difference(when);
    if (ago.inMinutes < 60) return 'Posted just now';
    if (ago.inHours < 24) return 'Posted ${ago.inHours} h ago';
    return 'Posted ${ago.inDays} ${ago.inDays == 1 ? 'day' : 'days'} ago';
  }

  static const matchesServices = 'Matches your services';
  static const publicJobNote =
      'A public job: any craftsman nearby can quote. Send yours, and the buyer compares the '
      'quotes and accepts one.';
  static const notInterested = 'Not Interested';
  static const hidden = 'Hidden from your job board.';
  static const customRequest = 'Custom request';

  // Request details.
  static const requestDetails = 'Project Request Details';
  static const buyerInfo = 'Buyer information';
  static const buyerWants = 'What the buyer wants';
  static const budget = 'Budget';
  static const deliverTo = 'Deliver to';
  static const materials = 'Materials';
  static const nextSteps = 'Quoting and next steps';
  static const nextStepsBody =
      'Sending a quote is not a booking. Agree on final arrangements directly with the buyer.';
  static String respondBy(DateTime when) => 'Respond by ${Formats.dateTime(when)}';
  static const yourQuote = 'Your quote';
  static String quoteLine(int total, int days) =>
      '${Formats.money(total)} · ${Formats.count(days, 'day')}';
  static const submitQuote = 'Submit a Quote';
  static const updateQuote = 'Update Quote';
  static const openChat = 'Open Chat';
  static const decline = 'Decline';
  static const declineTitle = 'Decline this request?';
  static const declineBody = 'The buyer sees that you declined. A short reason helps them.';
  static const declineHint = 'e.g. Fully booked this month.';
  static const keepRequest = 'Keep request';
  static const declined = 'Request declined.';
  static const viewJob = 'View Job';

  // Quote form.
  static const quoteTitle = 'Submit a Quote';
  static const labourFee = 'Labour fee (PKR) *';
  static const labourRequired = 'Enter your labour fee.';
  static const timeline = 'Estimated completion (days) *';
  static const timelineHint = 'e.g. 6';
  static const timelineRequired = 'Between 1 and 365 days.';
  static const arrangement = 'Material Arrangement';
  static const materialLines = 'Material lines';
  static const buyerSupplied = 'Supplied by the buyer: not in your total';
  static const extras = 'Extras';
  static const handover = 'Handover';
  static const buyerCollects = 'The buyer collects it';
  static const iDeliver = 'I deliver it';
  static const deliveryFee = 'Delivery fee (PKR)';
  static const details = 'Additional Details (optional)';
  static const detailsHint = 'Add notes for the buyer';
  static const offcuts = 'I may relist the leftover offcuts';
  static const quotedTotal = 'Quoted total';
  static const estimatesNote =
      'Price and time are estimates. Sending a quote does not commit you to the job.';
  static String validFor(int hours) =>
      'Your quote stays valid for ${Formats.count(hours, 'hour')}.';
  static const sendQuote = 'Submit Quote';
  static const quoteSentTitle = 'Quote submitted';
  static const quoteSentBody =
      'The buyer can compare it with other quotes and choose one. You will be notified.';
  static const backToRequests = 'Back to Requests';

  // Jobs.
  static const jobsTitle = 'Active Jobs';
  static const jobTabs = ['All', 'In Progress', 'Done'];
  static const jobDetails = 'Job Details';
  static const agreed = 'Agreed amounts';
  static const labour = 'Labour';
  static const materialEstimate = 'Materials';
  static const delivery = 'Delivery';
  static const total = 'Agreed total';
  static const paid = 'Recorded as paid';
  static const owed = 'Still owed';
  static const schedule = 'Schedule';
  static String days(int n) => Formats.count(n, 'working day');
  static String dueBy(DateTime when) => 'Due by ${Formats.date(when)}';
  static const collects = 'Buyer collects the piece';
  static const delivers = 'You deliver the piece';
  static const phone = 'Phone';
  static const payments = 'Payments';
  static const timelineTitle = 'Timeline';
  static const markReady = 'Mark Ready';
  static const markReadyTitle = 'Is the piece finished?';
  static const markReadyBody =
      'The buyer is told it is ready to collect, or that you will deliver it.';
  static const notYet = 'Not yet';
  static const complete = 'Complete Job';
  static const completeTitle = 'Complete this job?';
  static String completeBody(int owed) => owed > 0
      ? 'This records the final payment of ${Formats.money(owed)} as received. ReCraft never '
            'handles the money.'
      : 'The buyer has the piece and everything is paid.';
  static const recordPayment = 'Record Payment';
  static const paymentTitle = 'Record a payment';
  static const paymentBody = 'Cash or transfer you received from the buyer.';
  static const advance = 'Advance';
  static const otherPayment = 'Other';
  static const amount = 'Amount (PKR)';
  static const paymentNote = 'Note (optional)';
  static const save = 'Save';
  static const cancelJob = 'Cancel Job';
  static const cancelTitle = 'Cancel this job?';
  static const cancelBody =
      'Write what you agreed with the buyer about material already bought and any refund.';
  static const cancelHint = 'e.g. Buyer changed plans; I keep the timber, no refund.';
  static const keepJob = 'Keep job';
  static String acted(String action) => switch (action) {
    'ready' => 'Marked ready.',
    'complete' => 'Job completed.',
    'cancel' => 'Job cancelled.',
    'payment' => 'Payment recorded.',
    _ => 'Saved.',
  };

  // Manage Services.
  static const servicesTitle = 'Manage Services';
  static const servicesIntro =
      'Choose the specializations you want customers to see on your public profile. '
      'Descriptions are optional.';
  static const serviceDescription = 'Description (optional)';
  static const serviceDescriptionHint = 'Describe this service';
  static const startingPrice = 'Starting price (PKR, optional)';
  static const saveChanges = 'Save Changes';
  static const servicesSaved = 'Services saved';
  static const servicesSavedBody = 'Customers see these on your public profile.';
  static const done = 'Done';
  static String otherServices(int n) => '${Formats.count(n, 'other service')} kept as they are.';

  // Portfolio.
  static const portfolioTitle = 'My Portfolio';
  static const all = 'All';
  static const addProject = 'Add Project';
  static const editProject = 'Edit Project';
  static const projectPhotos = 'Project photos *';
  static const addPhotos = 'Add photos';
  static const cover = 'Cover';
  static const photoRequired = 'Add at least one photo.';
  static const projectTitle = 'Project title *';
  static const projectTitleHint = 'Enter a project title';
  static const titleRequired = 'Enter a title.';
  static const category = 'Category *';
  static const categoryHint = 'Select category';
  static const categoryRequired = 'Choose a category.';
  static const projectDescription = 'Description (optional)';
  static const projectDescriptionHint = 'Describe the materials, finish or process';
  static const saveProject = 'Save Project';
  static const projectOptions = 'Project options';
  static const edit = 'Edit';
  static const delete = 'Delete';
  static const deleteDetail = 'Remove it from your public profile.';
  static const deleteTitle = 'Delete this project?';
  static const deleteBody = 'It is removed from your portfolio and can’t be undone.';
  static const deleteProject = 'Delete project';
  static const keepProject = 'Keep project';
  static const projectSaved = 'Saved. An admin reviews new work before it shows publicly.';
  static const projectDeleted = 'Project deleted.';
  static const pendingReview = 'Pending review';
  static const rejected = 'Rejected';
  static const noProjectsTitle = 'No projects yet';
  static const noProjectsBody = 'Show buyers what you have made. Add your best pieces.';

  // Products.
  static const productsTitle = 'My Product Listings';
  static const searchProducts = 'Search products…';
  static const createProduct = 'Create Product Listing';
  static const editProduct = 'Edit Product Listing';
  static const productPhotosNote = 'Required · Add at least one clear product photo.';
  static const productInfo = 'Product Information';
  static const productName = 'Product Name *';
  static const productNameHint = 'e.g. Reclaimed Wood Bench';
  static const nameRequired = 'Enter a name of at least 3 letters.';
  static const productDescription = 'Description *';
  static const productDescriptionHint = 'Describe what you’re offering';
  static const descriptionRequired = 'Describe the product.';
  static const specifications = 'Specifications';
  static const dimensions = 'Dimensions in cm (optional)';
  static const lengthCm = 'Length';
  static const widthCm = 'Width';
  static const heightCm = 'Height';
  static const weight = 'Weight in kg (optional)';
  static const pricing = 'Pricing & Stock';
  static const price = 'Price (PKR) *';
  static const priceRequired = 'Enter a price.';
  static const quantity = 'Items ready to sell *';
  static const quantityRequired = 'At least 1';
  static const deliveryAvailable = 'Delivery available';
  static const deliveryNote = 'You deliver it yourself and agree the fee with the buyer.';
  static const preview = 'Preview Listing';
  static String eachPrice(int price) => Formats.money(price);
  static String inStock(int n) => '${Formats.count(n, 'item')} ready';
  static const restock = 'Restock';
  static const restockDetail = 'Set how many are ready to sell.';
  static const restockTitle = 'Restock';
  static const restockBody = 'How many are ready to sell now?';
  static const restocked = 'Stock updated.';
  static const noProductsTitle = 'No products yet';
  static const noProductsBody = 'List finished pieces you have ready to sell.';
}
