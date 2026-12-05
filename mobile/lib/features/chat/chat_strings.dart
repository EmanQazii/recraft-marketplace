import 'domain/conversation.dart';

/// Copy for the Chat tab and threads.
abstract final class ChatStrings {
  static const chat = 'Chat';
  static const search = 'Search conversations…';
  static const filterTitle = 'Show';
  static const all = 'All Conversations';
  static const unread = 'Unread';
  static const buying = 'Buying';
  static const selling = 'Selling & Crafting';
  static const write = 'Write a message…';
  static const send = 'Send';
  static const view = 'View';
  static const emptyTitle = 'No conversations yet';
  static const emptyBody =
      'Use Open Chat on a listing, product, order or job to talk to the other side.';
  static const noMatches = 'No conversations match';
  static const noMatchesBody = 'Try another name, item or filter.';
  static const loadFailed = 'Could not load your conversations';
  static const threadFailed = 'Could not load this conversation';
  static const retry = 'Try Again';
  static const firstMessage = 'Say hello. Messages stay in ReCraft.';
  static const sendFailed = 'Not sent. Tap send to try again.';
  static const openFailed = 'Chat could not be opened.';
  static const earlier = 'Load earlier messages';
  static const craftsmanChat =
      'Chat with a craftsman about one of their products, or after sending them a project request.';

  static String role(ChatRole role) => switch (role) {
    ChatRole.buyer => 'Buyer',
    ChatRole.seller => 'Seller',
    ChatRole.craftsman => 'Craftsman',
  };

  static String related(ChatContext context) => switch (context) {
    ChatContext.listing => 'RELATED LISTING',
    ChatContext.product => 'RELATED PRODUCT',
    ChatContext.order => 'RELATED PURCHASE REQUEST',
    ChatContext.job => 'RELATED JOB',
    ChatContext.request => 'RELATED PROJECT REQUEST',
  };

  static String viewLabel(ChatContext context) => switch (context) {
    ChatContext.listing || ChatContext.product => 'View Listing',
    ChatContext.order => 'View Request',
    ChatContext.job => 'View Job',
    ChatContext.request => 'View Project Request',
  };
}
