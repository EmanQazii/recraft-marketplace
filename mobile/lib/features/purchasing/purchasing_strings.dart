import '../../core/utils/formatters.dart';

/// Copy for Figma group 03 "Purchasing".
abstract final class PurchasingStrings {
  static const selectedItems = 'Selected Items';
  static const purchaseRequest = 'Purchase Request';
  static const requestDetails = 'Purchase Request Details';
  static const myRequests = 'My Purchase Requests';

  static const emptyCartTitle = 'No items selected';
  static const emptyCartBody = 'Add materials or products from Explore, then send one request.';
  static const browse = 'Browse Explore';
  static const qty = 'Qty';
  static const remove = 'Remove';
  static const subtotal = 'Subtotal';
  static String availableCount(int n) => '${Formats.count(n, 'piece')} available';
  static const itemsTotal = 'Estimated items total';
  static const continueToRequest = 'Continue to Request';
  static String added(String title) => '$title added to your items';
  static const view = 'View';

  static const selected = 'Selected items';
  static const yourDetails = 'Your details';
  static const detailsNote =
      'Sellers see your name. Your phone number stays private; arrange the rest through Chat.';
  static const receiving = 'Receiving preference';
  static const pickupBody = 'Arrange pickup directly with the seller through Chat.';
  static const sellerDeliveryBody = 'The seller delivers to your address.';
  static const platformBody = 'ReCraft arranges transport sized to your items.';
  static const free = 'Free';
  static String deliveryFee(int fee) => '+ ${Formats.money(fee)} delivery';
  static const unavailable = 'Unavailable for this selection';
  static const checking = 'Checking delivery options…';
  static const deliveryLocation = 'Delivery location';
  static const noLocationBody =
      'Add where the items should go to see seller delivery and ReCraft transport fees.';
  static const useMyLocation = 'Use My Location';
  static const chooseCity = 'Choose City';
  static const locating = 'Finding you…';
  static const currentLocation = 'Your current location';
  static String near(String city) => 'Near $city';
  static const cityCentreNote =
      'Fees use the city centre. Use your location for a closer estimate.';
  static const searchCity = 'Search cities';
  static const noCity = 'No city by that name.';
  static const locationNotSaved = 'Your location could not be saved. Try again.';
  static const myLocation = 'My Location';
  static const myLocationBody =
      'Used for distances in Explore, delivery fees and the cost of your projects.';
  static const locationNotSet = 'No location yet';
  static const locationNotSetBody = 'Use your phone’s position, or choose your city.';
  static const done = 'Done';
  static const address = 'Delivery address';
  static const addressHint = 'House, street, area and a landmark';
  static const addressRequired = 'Enter where the items should be delivered.';
  static const note = 'Note to seller (optional)';
  static const noteHint = 'Add any details you want the seller to know.';
  static const submit = 'Submit Request';
  static String submitMany(int n) => 'Submit $n Requests';
  static const noPayment = 'No payment is collected in ReCraft.';
  static const oneRequestPerItem =
      'Each item goes to its seller as a separate request, so each seller can reply on '
      'their own.';

  static const submittedTitle = 'Request Submitted!';
  static const submittedBody =
      'Your purchase request has been sent. The seller still needs to review it.';
  static String submittedManyBody(int n) =>
      '$n requests have been sent. Each seller still needs to review theirs.';
  static const partlyTitle = 'Some items were not sent';
  static const failedTitle = 'Your request was not sent';
  static const notSent = 'Not sent';
  static const requestId = 'Request ID';
  static const requestedItems = 'Requested items';
  static const estimatedTotal = 'Estimated total';
  static const status = 'Status';
  static const whatNext = 'What happens next';
  static const next1 = 'The seller receives your request.';
  static const next2 = 'The seller reviews the requested items.';
  static const next3 = 'You and the seller can discuss the details through Chat.';
  static const viewRequest = 'View My Request';
  static const viewRequests = 'View My Requests';
  static String backTo(String tab) => 'Back to $tab';
  static const backToItems = 'Back to Selected Items';

  static const submitted = 'Submitted';
  static const requested = 'Requested items';
  static const summary = 'Request summary';
  static const deliveryFeeLabel = 'Delivery fee';
  static const sellerInfo = 'Seller information';
  static const makerInfo = 'Maker information';
  static const receivingLabel = 'Receiving';
  static const shipTo = 'Deliver to';
  static const yourNote = 'Your note';
  static const timeline = 'Timeline';
  static const contactSeller = 'Contact Seller';
  static const cancelRequest = 'Cancel Request';
  static const acceptFee = 'Accept New Fee';
  static const declineFee = 'Decline and Cancel';
  static const cancelTitle = 'Cancel this request?';
  static const cancelBody = 'The seller will be told, and the items go back on sale.';
  static const cancelReasonHint = 'Tell the seller why (required once confirmed)';
  static const keepRequest = 'Keep Request';
  static const cancelled = 'Request cancelled.';
  static const received = "I've Received It";
  static const receivedTitle = 'Did you get everything?';
  static const receivedBody =
      'This completes the request. If something is missing or not as described, report a '
      'problem instead.';
  static const receivedConfirm = 'Yes, I Have It';
  static const notYet = 'Not Yet';
  static const receivedDone = 'Marked as received.';
  static const notReceived = "I Didn't Receive It";
  static const reportProblem = 'Report a Problem';
  static const disputeTitle = 'Tell ReCraft what went wrong';
  static const disputeBody =
      'An admin looks into it and contacts you and the seller. The request is on hold until '
      'they decide.';
  static const disputeHint = 'What happened? For example, the items never arrived.';
  static const disputeSend = 'Send to ReCraft';
  static const keepWaiting = 'Go Back';
  static const disputeSent = 'Sent. An admin will look into it.';
  static const feeAccepted = 'New fee accepted.';
  static String expires(DateTime at) => 'Expires ${Formats.dateTime(at)} if nobody acts.';
  static const noRequestsTitle = 'No purchase requests yet';
  static const noRequestsBody = 'Requests you send to sellers and makers appear here.';
  static String itemsCount(int n) => Formats.count(n, 'item');
}
