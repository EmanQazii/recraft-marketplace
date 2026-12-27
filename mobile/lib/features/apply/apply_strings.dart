import '../account/domain/capabilities.dart';

/// Copy for the provider application (Figma "08 · Provider Application").
abstract final class ApplyStrings {
  static const title = 'Provider Application';
  static const steps = ['Choose role', 'Your details', 'Role details', 'Review & submit'];
  static const continueLabel = 'Continue';
  static const loadFailed = 'We could not load your application.';
  static const retry = 'Try again';

  // Step 1.
  static const roleTitle = 'Become a ReCraft Provider';
  static const roleBody = 'Choose how you want to participate on ReCraft.';
  static const seller = 'Seller';
  static const sellerBody = 'List surplus wood, tiles, marble and other materials.';
  static const craftsman = 'Craftsman';
  static const craftsmanBody =
      'Showcase your skills, receive project requests and sell handmade products.';
  static const both = 'Both';
  static const bothBody = 'Apply for both roles.';

  static String roleName(ProfileKind kind) => kind == ProfileKind.seller ? seller : craftsman;

  /// Why a role cannot be chosen right now.
  static String unavailable(ProfileKind kind, ProfileStatus status) => switch (status) {
    ProfileStatus.pending => 'Your ${roleName(kind).toLowerCase()} application is under review.',
    ProfileStatus.approved => 'You are already an approved ${roleName(kind).toLowerCase()}.',
    ProfileStatus.suspended => 'Your ${roleName(kind).toLowerCase()} workspace is suspended.',
    _ => '',
  };

  static const nothingToApply =
      'You have applied for both roles. Follow their review on Application Status.';

  // Step 2.
  static const detailsTitle = 'Your Details';
  static const detailsBody =
      'Check your contact details and set the place buyers collect from or see distances to.';
  static const contact = 'Contact';
  static const contactNote =
      'From your account. Your phone number stays private; buyers reach you through Chat.';
  static const location = 'Location';
  static const locationNote =
      'Your pickup point (seller) or workshop (craftsman). Distances and delivery fees are '
      'measured from it.';
  static const useMyLocation = 'Use My Current Location';
  static const locating = 'Finding you…';
  static const pinFromDevice = 'Pin set from your current location';
  static String pinFromCity(String city) =>
      'Pin set at the centre of $city. Use your current location for an exact pin.';
  static const pinSaved = 'Pin saved on your profile';
  static const pinRequired = 'Choose your city or use your current location to continue.';
  static const cityCentreNote =
      'A city-centre pin gives rough distances. Use your current location when you are at your '
      'workshop or pickup point.';
  static const city = 'City';
  static const cityHint = 'Select your city';
  static const cityHintAny = 'Search any city';
  static String cityIn(String province) => 'City in $province';
  static const cityRequired = 'Choose your city.';
  static const searchCity = 'Search city or town';
  static const noCity = 'No city by that name. Check the spelling, or type the full name.';
  static String useTypedCity(String name) => 'Use “$name” (not in the list)';
  static const province = 'Province';
  static const provinceHint = 'Select province';
  static String cityCount(int n) => n == 1 ? '1 city' : '$n cities';
  static const address = 'Area or Address (optional)';

  // Changing the point later, from Profile & Settings or a listing.
  static String point(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => 'Pickup Location',
    ProfileKind.craftsman => 'Workshop Location',
  };
  static String pointNote(ProfileKind kind) => switch (kind) {
    ProfileKind.seller =>
      'Where buyers collect from. Your listings move with it, so their distances and delivery '
          'fees follow the new place.',
    ProfileKind.craftsman =>
      'Where you work. Your products and the public jobs near you follow the new place.',
  };
  static const savePoint = 'Save Location';
  static const pointSaved = 'Location updated.';
  static const addressHint = 'e.g. Gulgasht Colony';
  static const delivery = 'Delivery';
  static const offersDelivery = 'I can deliver';
  static const offersDeliveryNote = 'Buyers may ask you to deliver within your radius.';
  static const radius = 'Delivery Radius (km)';
  static const baseFee = 'Base Fee (PKR)';
  static const feePerKm = 'Fee per km (PKR)';
  static const radiusInvalid = 'Enter 1 to 500 km.';
  static const feeInvalid = 'Enter an amount, 0 or more.';

  // Step 3.
  static const roleDetailsTitle = 'Role Details';
  static const roleDetailsBody =
      'Share the information and photos for each role you’re applying for.';
  static const sellerInformation = 'Seller Information';
  static const businessName = 'Business / Workshop Name';
  static const businessNameHint = 'Enter your workshop name';
  static const nameRequired = 'Enter at least 2 characters.';
  static const craftsmanInformation = 'Craftsman Information';
  static const displayName = 'Name Buyers See';
  static const displayNameHint = 'Your name or your workshop’s';
  static const specializations = 'Specializations';
  static const specializationsNote = 'Select all that apply.';
  static const specializationsRequired = 'Choose at least one specialization.';
  static const years = 'Years of Experience';
  static const yearsHint = 'Enter years of experience';
  static const yearsInvalid = 'Enter 0 to 80 years.';
  static const about = 'About Your Work';
  static const aboutHint = 'Describe your work and approach';
  static const workPhotos = 'Previous Work Photos · required';
  static const workPhotosNote = 'Add at least one photo of completed work.';
  static const workPhotosOptional = 'Previous Work Photos';
  static const workPhotosHave =
      'Your portfolio already has a project with photos. Add more if you like.';
  static const addPhotos = 'Add photos';
  static const cover = 'Cover';
  static const workPhotoRequired = 'Add at least one photo of your work.';
  static const workProjectTitle = 'Previous work';

  // Step 4.
  static const reviewTitle = 'Review Your Application';
  static const reviewBody = 'Check your details before you submit for review.';
  static const selectedRole = 'Selected Role';
  static const edit = 'Edit';
  static const notSet = 'Not set';
  static String deliveryLine(int radius, int base, int perKm) =>
      'Delivers within $radius km · PKR $base + PKR $perKm per km';
  static const noDelivery = 'Pickup only, no delivery';
  static String yearsLine(int years) => '$years ${years == 1 ? 'year' : 'years'} of experience';
  static String photosLine(int n) => '$n previous-work ${n == 1 ? 'photo' : 'photos'} to upload';
  static const portfolioReady = 'Portfolio photos already on your profile';
  static const confirm = 'I confirm that the information provided is correct.';
  static const confirmRequired = 'Confirm your details to submit.';
  static const submit = 'Submit Application';

  // Submitted.
  static const submittedTitle = 'Application Submitted';
  static const submittedBody =
      'Your application has been sent for admin review. You’ll receive an update when the '
      'review is complete.';
  static const viewStatus = 'View Application Status';
  static const backToStudio = 'Back to Studio';

  // Status.
  static const statusTitle = 'Application Status';
  static const yourApplications = 'Your Applications';
  static const yourApplicationsBody =
      'Track the review and workspace access for each role separately.';
  static const noApplications = 'No applications yet';
  static const noApplicationsBody = 'Submitted applications will appear here.';
  static const apply = 'Apply Now';
  static String submittedOn(String date) => 'Submitted $date';
  static const draftBody = 'You have not sent this application yet.';
  static const pendingBody = 'Your application is under review.';
  static const approvedBody = 'Your application is approved. You can now access your workspace.';
  static const suspendedBody =
      'Your workspace is suspended. You can finish open work but not start new work.';
  static const reviewReason = 'Reason from the review team';
  static const openWorkspace = 'Open Workspace';
  static const continueApplication = 'Continue Application';
  static const resubmit = 'Edit & Resubmit';

  /// The backend's `missing_for_approval` codes.
  static String missing(String code) => switch (code) {
    'location' => 'Set your location.',
    'skills' => 'Choose at least one specialization.',
    'portfolio_item_with_photo' => 'Add a photo of your previous work.',
    _ => code,
  };
}
