import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';

/// Where Plan cards and buttons lead, kept in one place.
extension PlanNavigation on BuildContext {
  void openProject(String slug) => push(AppRoutes.project(slug));

  /// Every project idea; [search] focuses the search field straight away.
  void browseProjects({bool search = false}) => push(AppRoutes.projects, extra: search);

  void openQuoteRequest(int id) => push(AppRoutes.quoteRequest(id));

  /// "Add more" on the request form: pick craftsmen, then come back.
  void addMoreCraftsmen() => push(AppRoutes.craftsmanDiscovery, extra: true);
}
