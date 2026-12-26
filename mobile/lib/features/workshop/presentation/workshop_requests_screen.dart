import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../explore/explore_strings.dart';
import '../application/workshop_providers.dart';
import '../domain/workshop_request.dart';
import '../workshop_strings.dart';
import 'widgets/workshop_cards.dart';

/// Figma "ReCraft · Project Requests" (187:2433): the Job board of public jobs nearby
/// (`GET /requests/open-jobs`), then the requests the craftsman was invited to or quoted
/// (`GET /requests?role=crafting`), split by their own invitation into New, Responded and
/// Closed. Quoting a public job moves it from the board to Responded.
class WorkshopRequestsScreen extends ConsumerStatefulWidget {
  const WorkshopRequestsScreen({super.key});

  @override
  ConsumerState<WorkshopRequestsScreen> createState() => _WorkshopRequestsScreenState();
}

class _WorkshopRequestsScreenState extends ConsumerState<WorkshopRequestsScreen> {
  InvitationFilter _filter = InvitationFilter.fresh;

  /// The Job board tab, before the invitation tabs.
  bool _board = false;

  int get _tab => _board ? 0 : _filter.index + 1;

  Widget _empty(IconData icon, String title, String message) => ListView(
    children: [
      const SizedBox(height: AppSpacing.xxl),
      EmptyState(icon: icon, title: title, message: message),
    ],
  );

  Widget _failed(Object error, VoidCallback retry) => ListView(
    children: [
      const SizedBox(height: AppSpacing.xxl),
      EmptyState(
        icon: Icons.cloud_off_outlined,
        title: ExploreStrings.loadFailed,
        message: error is ApiException ? error.message : '',
        action: AppButton.secondary(label: ExploreStrings.retry, expand: false, onPressed: retry),
      ),
    ],
  );

  Widget _loading(EdgeInsets padding) => ListView.separated(
    padding: padding,
    itemCount: 3,
    separatorBuilder: (_, _) => const SizedBox(height: 14),
    itemBuilder: (_, _) => const Skeleton(height: 120, radius: 16),
  );

  Widget _boardBody(EdgeInsets padding) => switch (ref.watch(openJobsProvider)) {
    AsyncData(:final value) when value.isEmpty => _empty(
      Icons.campaign_outlined,
      WorkshopStrings.noBoardJobsTitle,
      WorkshopStrings.noBoardJobsBody,
    ),
    AsyncData(:final value) => ListView.separated(
      padding: padding,
      itemCount: value.length,
      separatorBuilder: (_, _) => const SizedBox(height: 14),
      itemBuilder: (context, i) => Entrance(
        key: ValueKey(value[i].id),
        delay: AppMotion.staggered(i.clamp(0, 6)),
        child: OpenJobCard(
          job: value[i],
          onTap: () => context.push(AppRoutes.workshopRequest(value[i].id)),
        ),
      ),
    ),
    AsyncError(:final error) => _failed(error, () => ref.invalidate(openJobsProvider)),
    _ => _loading(padding),
  };

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final requests = ref.watch(workshopRequestsProvider);
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.xs,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );
    final Widget body = _board
        ? _boardBody(padding)
        : switch (requests) {
            AsyncData(:final value) => () {
              final shown = value.where(_filter.matches).toList();
              if (shown.isEmpty) {
                return ListView(
                  children: const [
                    SizedBox(height: AppSpacing.xxl),
                    EmptyState(
                      icon: Icons.inbox_outlined,
                      title: WorkshopStrings.noRequestsHere,
                      message: WorkshopStrings.noRequestsHereBody,
                    ),
                  ],
                );
              }
              return ListView.separated(
                padding: padding,
                itemCount: shown.length,
                separatorBuilder: (_, _) => const SizedBox(height: 14),
                itemBuilder: (context, i) => Entrance(
                  key: ValueKey(shown[i].id),
                  delay: AppMotion.staggered(i.clamp(0, 6)),
                  child: WorkshopRequestCard(
                    request: shown[i],
                    onTap: () => context.push(AppRoutes.workshopRequest(shown[i].id)),
                  ),
                ),
              );
            }(),
            AsyncError(:final error) => ListView(
              children: [
                const SizedBox(height: AppSpacing.xxl),
                EmptyState(
                  icon: Icons.cloud_off_outlined,
                  title: ExploreStrings.loadFailed,
                  message: error is ApiException ? error.message : '',
                  action: AppButton.secondary(
                    label: ExploreStrings.retry,
                    expand: false,
                    onPressed: () => ref.invalidate(workshopRequestsProvider),
                  ),
                ),
              ],
            ),
            _ => ListView.separated(
              padding: padding,
              itemCount: 3,
              separatorBuilder: (_, _) => const SizedBox(height: 14),
              itemBuilder: (_, _) => const Skeleton(height: 170, radius: 16),
            ),
          };

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.requestsTitle),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.sm,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            child: SegmentedTabs(
              labels: [WorkshopStrings.jobBoard, for (final f in InvitationFilter.values) f.label],
              selected: _tab,
              onChanged: (i) => setState(() {
                _board = i == 0;
                if (i > 0) _filter = InvitationFilter.values[i - 1];
              }),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => _board
                  ? ref.refresh(openJobsProvider.future)
                  : ref.refresh(workshopRequestsProvider.future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(key: ValueKey(_tab), child: body),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
