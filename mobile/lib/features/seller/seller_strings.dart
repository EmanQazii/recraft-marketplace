import '../../core/utils/formatters.dart';

/// Copy for the Seller Workspace (Figma group 05).
abstract final class SellerStrings {
  // Workspace.
  static const workspaceTitle = 'Seller Workspace';
  static const overview = 'Overview';
  static const activeListings = 'Active Listings';
  static const pendingRequests = 'Pending Requests';
  static const quickActions = 'Quick Actions';
  static const addMaterial = 'Add Material';
  static const viewRequests = 'View Requests';
  static const myListings = 'My Listings';
  static const manageAll = 'Manage All Listings';
  static const recentRequests = 'Recent Requests';
  static const viewAllRequests = 'View all requests';
  static const noListingsTitle = 'No listings yet';
  static const noListingsBody = 'Add your first material so buyers and makers can find it.';
  static const noRequestsTitle = 'No requests yet';
  static const noRequestsBody = 'Purchase requests from buyers will appear here.';
  static const suspended =
      'Your seller profile is suspended. You can finish open requests, but not add or relist '
      'materials.';

  // My Material Listings.
  static const listingsTitle = 'My Material Listings';
  static const searchHint = 'Search materials…';
  static const tabs = ['All', 'Active', 'Sold', 'Inactive'];
  static const edit = 'Edit';
  static const moreOptions = 'More options';
  static const rejectionReason = 'Rejection reason';
  static const noMatchesTitle = 'Nothing here';
  static const noMatchesBody = 'No listings match this view.';
  static String available(int n) => '${Formats.count(n, 'piece')} available';
  static String perPiece(int price) => '${Formats.money(price)} / piece';
  static String needs(List<String> missing) =>
      'Add ${missing.map(_missingLabel).join(' and ')} to submit.';
  static String _missingLabel(String code) => switch (code) {
    'photo' => 'a photo',
    'seller_location' => 'a pickup location to your seller profile',
    _ => code.replaceAll('_', ' '),
  };

  // Listing options.
  static const optionsTitle = 'Listing options';
  static const submit = 'Submit for Review';
  static const submitDetail = 'Send this draft to an admin for approval.';
  static const markSold = 'Mark as Sold';
  static const markSoldDetail = 'Hide it from buyers until you restock.';
  static const deactivate = 'Deactivate';
  static const deactivateDetail = 'Take it down. You can relist it later.';
  static const relist = 'Relist';
  static const relistDetail = 'Bring it back as a draft to edit and resubmit.';
  static const deactivateTitle = 'Deactivate this listing?';
  static const deactivateBody =
      'Buyers will no longer see it. Open requests are not affected, and you can relist it later.';
  static const keepListing = 'Keep listing';
  static const soldTitle = 'Mark as sold?';
  static const soldBody = 'The listing is hidden from buyers. Edit the quantity to sell it again.';
  static String done(String action) => switch (action) {
    'mark_sold_out' => 'Marked as sold.',
    'archive' => 'Listing deactivated.',
    'relist' => 'Moved back to drafts.',
    'submit' => 'Submitted for review.',
    _ => 'Saved.',
  };

  // Create / edit.
  static const createTitle = 'Create Material Listing';
  static const editTitle = 'Edit Material Listing';
  static const photos = 'Photos';
  static const photosNote = 'Required · Add clear photos of the whole lot. The first is the cover.';
  static const addPhotos = 'Add photos';
  static const cover = 'Cover';
  static const photoRequired = 'Add at least one photo.';
  static const information = 'Material Information';
  static const name = 'Material Name *';
  static const nameHint = 'e.g. Fir Wood Offcuts';
  static const nameRequired = 'Enter a name of at least 3 letters.';
  static const category = 'Category *';
  static const categoryHint = 'Select category';
  static const categoryRequired = 'Choose a category.';
  static const description = 'Description *';
  static const descriptionHint = 'Describe what you’re offering';
  static const descriptionRequired = 'Describe the material.';
  static const specifications = 'Specifications';
  static const sizeUnit = 'Measured in';
  static String length(String unit) => 'Length ($unit) *';
  static String width(String unit) => 'Width ($unit) *';
  static String thickness(String unit) => 'Thick ($unit) *';
  static const conditionTitle = 'Condition';
  static String gradeDetail(String code) => switch (code) {
    'A' => 'As new, no marks',
    'B' => 'Light marks, small knots or old holes',
    _ => 'Visible wear; needs cleaning up before use',
  };
  static const sizeRequired = 'Required';
  static const irregularSizeNote = 'For irregular pieces, enter the largest clean rectangle.';
  static const sizesNote = 'The length runs along the grain.';
  static const quantity = 'Quantity (pieces) *';
  static const quantityHint = 'e.g. 8';
  static const quantityRequired = 'At least 1';
  static const condition = 'Condition *';
  static const conditionHint = 'Select condition';
  static const conditionRequired = 'Choose a condition.';
  static const colour = 'Colour (optional)';
  static const colourHint = 'e.g. Natural, dark brown';
  static const finish = 'Finish (optional)';
  static const finishHint = 'e.g. Raw, varnished';
  static const pricing = 'Pricing & Location';
  static const price = 'Price per piece (PKR) *';
  static const priceRequired = 'Enter a price.';
  static const pickupLocation = 'Pickup location';
  static const pickupFromProfile = 'The same for all your listings.';
  static const changePickup = 'Change';
  static const addPickup = 'Add';
  static const noPickupLocation =
      'Your seller profile has no pickup location yet. Add one before submitting.';
  static const delivery = 'Delivery';
  static const deliveryAvailable = 'Delivery available';
  static const deliveryNote = 'You deliver it yourself and agree the fee with the buyer.';
  static const pickupAvailable = 'Self-pickup available';
  static const pickupTerms = 'Arrange pickup and payment directly with the buyer.';
  static const preview = 'Preview Listing';
  static const requiredTitle = 'Complete the required fields';
  static const requiredBody =
      'Complete the fields marked with * and add at least one photo of the material.';
  static const backToListing = 'Back to listing';
  static const reviewNote =
      'Changing the category, sizes, condition or photos of a live listing sends it back to '
      'review.';

  // Preview and result.
  static const previewTitle = 'Listing preview';
  static const saveChanges = 'Save Changes';
  static const submittedTitle = 'Submitted for review';
  static const submittedBody =
      "Your listing won't be visible to buyers until an admin approves it. If it's rejected, "
      "you'll see the reason and can edit and resubmit.";
  static const savedTitle = 'Changes saved';
  static const savedBody = 'Your listing is updated and still visible to buyers.';
  static const draftTitle = 'Saved as a draft';
  static const backToListings = 'Back to Material Listings';
  static const photosFailed = 'Some photos could not be uploaded. Edit the listing to try again.';
  static String sizesLine(String l, String w, String t, String unit, String thicknessUnit) =>
      '$l × $w $unit · $t $thicknessUnit thick';

  // Purchase requests.
  static const requestsTitle = 'Purchase Requests';
  static const requestTabs = ['All', 'Pending', 'Responded'];
  static const viewRequest = 'View Request';
  static String itemsCount(int n) => Formats.count(n, 'requested item');

  // Request details.
  static const requestDetails = 'Purchase Request Details';
  static const buyerInfo = 'Buyer information';
  static const requestedItems = 'Requested items';
  static const receiving = 'Delivery or self-pickup';
  static const receivingNote =
      'Confirm the receiving method, any delivery charge, and payment directly with the buyer. '
      'ReCraft does not collect payments.';
  static const shipTo = 'Deliver to';
  static const buyerNote = 'Buyer’s note';
  static const itemsTotal = 'Items total';
  static const deliveryFee = 'Delivery fee';
  static const free = 'Free';
  static const total = 'Total';
  static const timeline = 'Timeline';
  static const contactBuyer = 'Contact Buyer';
  static const accept = 'Accept Request';
  static const acceptTitle = 'Accept this request?';
  static const acceptBody =
      'The buyer is told right away, and you can arrange the handover together in Chat.';
  static const notNow = 'Not now';
  static const decline = 'Decline';
  static const declineTitle = 'Decline this request?';
  static const declineBody = 'Tell the buyer why. The items go back into stock.';
  static const declineHint = 'e.g. These pieces were sold at the yard.';
  static const keepRequest = 'Keep request';
  static const changeFee = 'Change Delivery Fee';
  static const feeTitle = 'Change the delivery fee';
  static const feeBody =
      'The buyer can accept the new fee or cancel. Once you accept a request the fee is fixed.';
  static const newFee = 'New delivery fee (PKR)';
  static const feeReason = 'Reason (optional)';
  static const feeReasonHint = 'e.g. The address is outside the city.';
  static const sendFee = 'Send New Fee';
  static const markReady = 'Mark Ready for Pickup';
  static const outForDelivery = 'Mark Out for Delivery';
  static const complete = 'Mark Completed';
  static const completeTitle = 'Mark this order completed?';
  static const completeBody =
      'Do this once the buyer has the items and you have been paid. ReCraft records the sale; '
      'it never handles the money.';
  static const cancelOrder = 'Cancel Order';
  static const cancelTitle = 'Cancel this order?';
  static const cancelBody = 'Tell the buyer why. The items go back into stock.';
  static const cancelHint = 'e.g. The delivery could not be made.';
  static String acted(String action) => switch (action) {
    'confirm' => 'Request accepted. Arrange the handover in Chat.',
    'reject' => 'Request declined.',
    'revise-fee' => 'New fee sent to the buyer.',
    'ready' => 'Marked ready for pickup.',
    'out-for-delivery' => 'Marked out for delivery.',
    'complete' => 'Order completed.',
    'cancel' => 'Order cancelled.',
    _ => 'Saved.',
  };
}
