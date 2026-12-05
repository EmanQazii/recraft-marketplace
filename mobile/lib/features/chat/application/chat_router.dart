import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/router/app_routes.dart';
import '../../workshop/data/workshop_repository.dart';
import '../domain/conversation.dart';

/// Where a thread's "View" link goes, from the user's side of the item.
class ChatRouter {
  ChatRouter(this._workshop);

  final WorkshopRepository _workshop;

  Future<String> relatedRoute(Conversation c) async {
    final id = c.contextId;
    final provider = c.iAmProvider;
    return switch (c.context) {
      ChatContext.listing => AppRoutes.listing(id),
      ChatContext.product => AppRoutes.product(id),
      ChatContext.order => provider ? AppRoutes.sellerRequest(id) : AppRoutes.order(id),
      ChatContext.request => provider ? AppRoutes.workshopRequest(id) : AppRoutes.quoteRequest(id),
      // The customer follows a job on the request it came from.
      ChatContext.job =>
        provider
            ? AppRoutes.workshopJob(id)
            : AppRoutes.quoteRequest((await _workshop.job(id)).requestId),
    };
  }
}

final chatRouterProvider = Provider<ChatRouter>(
  (ref) => ChatRouter(ref.watch(workshopRepositoryProvider)),
);
