import 'domain/capabilities.dart';

/// Copy for the Studio tab and Profile & Settings (Figma "Studio Home", "Profile &
/// Settings", "Confirm log out").
abstract final class AccountStrings {
  static const buyerProfile = 'Buyer Profile';
  static const buyerProfileBody = 'Manage personal information and account preferences.';
  static const profileAndSettings = 'Profile & Settings';
  static const applicationStatus = 'Application Status';
  static const retry = 'Try again';
  static const loadFailed = 'We could not load your workspaces.';

  static String workspace(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => 'Seller Workspace',
    ProfileKind.craftsman => 'Craftsman Workspace',
  };

  static String workspaceBody(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => 'Manage materials and product listings.',
    ProfileKind.craftsman => 'Manage services, portfolio and quote requests.',
  };

  static String invite(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => 'Sell surplus wood, tiles, marble and more to people nearby.',
    ProfileKind.craftsman => 'Offer your skills, show your portfolio and quote on jobs.',
  };

  static String open(ProfileKind kind) => 'Open ${workspace(kind)}';

  static String become(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => 'Become a Seller',
    ProfileKind.craftsman => 'Become a Craftsman',
  };

  static const continueApplication = 'Continue Application';
  static const updateApplication = 'Update Application';

  static String status(ProfileStatus status) => switch (status) {
    ProfileStatus.none => 'Not started',
    ProfileStatus.draft => 'Draft',
    ProfileStatus.pending => 'Under review',
    ProfileStatus.approved => 'Approved',
    ProfileStatus.rejected => 'Not approved',
    ProfileStatus.suspended => 'Suspended',
  };

  static const adminNote =
      'Admin accounts manage ReCraft from the admin panel, so workspaces are not available '
      'here.';

  // Profile & Settings.
  static const personalInformation = 'Personal Information';
  static const myAccount = 'My Account';
  static const savedItems = 'Saved Items';
  static const buyingPreferences = 'Buying Preferences';
  static const myWorkspaces = 'My Workspaces';
  static const preferences = 'Preferences';
  static const notifications = 'Notifications';
  static const helpAndSupport = 'Help & Support';
  static const about = 'About';
  static const aboutReCraft = 'About ReCraft';
  static const terms = 'Terms & Conditions';
  static const privacy = 'Privacy Policy';
  static const logOut = 'Log Out';
  static const soon = 'Soon';
  static const notSet = 'Not set';

  static const name = 'Name';
  static const email = 'Email';
  static const phone = 'Phone';
  static const detailsNote =
      'Changing these details is not available in the app yet. Contact ReCraft support if '
      'something is wrong.';

  static const helpBody =
      'Questions about an order, a job or your account? Message the seller or craftsman from '
      'Chat, or contact ReCraft support from the email address on your account.';
  static const aboutBody =
      'ReCraft is a marketplace for reclaimed and surplus materials: find materials, plan '
      'projects and work with skilled craftsmen to give them a second life.';
  static const policyBody = 'The full document will be published here before ReCraft launches.';

  static const logOutTitle = 'Log out of ReCraft?';
  static const logOutBody = 'You’ll need to log in again to access your account.';
  static const stayLoggedIn = 'Stay Logged In';
}
