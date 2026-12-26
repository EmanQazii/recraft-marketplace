import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/router/app_routes.dart';
import '../../workshop/data/workshop_repository.dart';
import '../domain/app_notification.dart';

/// Where tapping a notification goes. The chip says which side of the item the user is on
/// (buying, selling or crafting), the payload which item.
class NotificationRouter {
  NotificationRouter(this._workshop);

  final WorkshopRepository _workshop;

  /// The route to open, or null when there is nothing to show (a report outcome).
  Future<String?> routeFor(AppNotification n) async {
    final buying = n.chip == NotificationChip.buying;
    switch (n.subject) {
      case 'order':
        final id = n.idOf('order_id');
        if (id == null) return null;
        return buying ? AppRoutes.order(id) : AppRoutes.sellerRequest(id);
      case 'job':
        final id = n.idOf('job_id');
        return id == null ? null : _job(id, buying: buying);
      case 'request' || 'quote':
        final id = n.idOf('request_id');
        if (id == null) return null;
        if (!buying && n.event == 'accepted') {
          final job = n.idOf('job_id');
          if (job != null) return AppRoutes.workshopJob(job);
        }
        return buying ? AppRoutes.quoteRequest(id) : AppRoutes.workshopRequest(id);
      case 'listing':
        final id = n.idOf('listing_id');
        if (id == null) return null;
        return switch (n.event) {
          'reject' => AppRoutes.editListing(id),
          'remove' => AppRoutes.sellerListings,
          _ => AppRoutes.listing(id),
        };
      case 'product':
        final id = n.idOf('product_id');
        if (id == null) return null;
        return switch (n.event) {
          'reject' => AppRoutes.editProduct(id),
          'remove' => AppRoutes.workshopProducts,
          _ => AppRoutes.product(id),
        };
      case 'portfolio_item':
        return AppRoutes.workshopPortfolio;
      case 'profile':
        return AppRoutes.applications;
      case 'review':
        final job = n.idOf('job_id');
        if (job != null) return _job(job, buying: buying);
        final product = n.idOf('product_id');
        if (product != null) return AppRoutes.product(product);
        final order = n.idOf('order_id');
        if (order == null) return null;
        return buying ? AppRoutes.order(order) : AppRoutes.sellerRequest(order);
      default:
        return null;
    }
  }

  /// The craftsman has a job screen; the customer follows the job on their request.
  Future<String> _job(int id, {required bool buying}) async {
    if (!buying) return AppRoutes.workshopJob(id);
    final job = await _workshop.job(id);
    return AppRoutes.quoteRequest(job.requestId);
  }
}

final notificationRouterProvider = Provider<NotificationRouter>(
  (ref) => NotificationRouter(ref.watch(workshopRepositoryProvider)),
);
