import 'domain/saved_item.dart';

/// Copy for Saved Items.
abstract final class SavedStrings {
  static const title = 'Saved Items';
  static const tabs = ['All', 'Materials', 'Products', 'Project Ideas'];
  static const remove = 'Remove from Saved';
  static const removed = 'Removed from Saved Items.';
  static const unavailable = 'No longer available';
  static const deleted = 'This item was removed';
  static const loadFailed = 'Could not load your saved items';
  static const retry = 'Try Again';
  static const emptyTitle = 'Nothing saved yet';
  static const emptyBody =
      'Tap the heart on materials, products, project ideas and craftsmen to keep them here.';
  static const explore = 'Explore';

  static String kind(SavedType type) => switch (type) {
    SavedType.listing => 'Material',
    SavedType.product => 'Product',
    SavedType.template => 'Project idea',
    SavedType.craftsman => 'Craftsman',
  };

  static String view(SavedType type) => switch (type) {
    SavedType.listing || SavedType.product => 'View Listing',
    SavedType.template => 'View Project',
    SavedType.craftsman => 'View Profile',
  };
}
