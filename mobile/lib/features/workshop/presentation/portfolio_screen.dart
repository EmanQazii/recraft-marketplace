import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/option_sheet.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/media/image_thumb.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/choice_pill.dart';
import '../../explore/explore_strings.dart';
import '../application/workshop_providers.dart';
import '../data/showcase_repository.dart';
import '../domain/showcase.dart';
import '../workshop_strings.dart';
import 'widgets/project_sheet.dart';

/// Figma "ReCraft · My Portfolio" (187:2415) from `GET /craftsmen/me/portfolio`: category
/// chips, a two-column grid of projects with their options (edit, delete), and Add Project.
/// New or edited work waits for an admin, so its review state is shown on the card.
class PortfolioScreen extends ConsumerStatefulWidget {
  const PortfolioScreen({super.key});

  @override
  ConsumerState<PortfolioScreen> createState() => _PortfolioScreenState();
}

class _PortfolioScreenState extends ConsumerState<PortfolioScreen> {
  String? _category;

  Future<void> _add() async {
    final messenger = ScaffoldMessenger.of(context);
    if (await showProjectSheet(context)) {
      ref.invalidate(portfolioProvider);
      messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.projectSaved)));
    }
  }

  Future<void> _options(PortfolioItem item) async {
    final messenger = ScaffoldMessenger.of(context);
    final action = await showOptionSheet<String>(
      context,
      title: WorkshopStrings.projectOptions,
      options: const [
        SheetOption(value: 'edit', label: WorkshopStrings.edit),
        SheetOption(
          value: 'delete',
          label: WorkshopStrings.delete,
          detail: WorkshopStrings.deleteDetail,
        ),
      ],
    );
    if (action == null || !mounted) return;
    if (action == 'edit') {
      if (await showProjectSheet(context, item: item)) {
        ref.invalidate(portfolioProvider);
        messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.projectSaved)));
      }
      return;
    }
    final ok = await showConfirmSheet(
      context,
      title: WorkshopStrings.deleteTitle,
      message: WorkshopStrings.deleteBody,
      confirmLabel: WorkshopStrings.deleteProject,
      cancelLabel: WorkshopStrings.keepProject,
    );
    if (!ok) return;
    try {
      await ref.read(showcaseRepositoryProvider).deleteProject(item.id);
      messenger.showSnackBar(const SnackBar(content: Text(WorkshopStrings.projectDeleted)));
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
    ref.invalidate(portfolioProvider);
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final portfolio = ref.watch(portfolioProvider);
    final items = portfolio.value ?? const <PortfolioItem>[];
    final categories = {for (final i in items) ?i.categoryName}.toList();
    final shown = _category == null
        ? items
        : items.where((i) => i.categoryName == _category).toList();

    final Widget body = switch (portfolio) {
      AsyncData() when items.isEmpty => ListView(
        children: const [
          SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.photo_library_outlined,
            title: WorkshopStrings.noProjectsTitle,
            message: WorkshopStrings.noProjectsBody,
          ),
        ],
      ),
      AsyncData() => GridView.builder(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          AppSpacing.xs,
          AppSpacing.pageGutter,
          AppSpacing.lg,
        ),
        gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
          maxCrossAxisExtent: 220,
          mainAxisSpacing: 12,
          crossAxisSpacing: 10,
          mainAxisExtent: 226,
        ),
        itemCount: shown.length,
        itemBuilder: (context, i) => Entrance(
          key: ValueKey(shown[i].id),
          delay: AppMotion.staggered(i.clamp(0, 6)),
          child: _ProjectCard(item: shown[i], onOptions: () => _options(shown[i])),
        ),
      ),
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
              onPressed: () => ref.invalidate(portfolioProvider),
            ),
          ),
        ],
      ),
      _ => GridView.count(
        crossAxisCount: 2,
        padding: const EdgeInsets.all(AppSpacing.pageGutter),
        mainAxisSpacing: 12,
        crossAxisSpacing: 10,
        childAspectRatio: 0.75,
        children: List.generate(4, (_) => const Skeleton(radius: 16)),
      ),
    };

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.portfolioTitle),
      body: Column(
        children: [
          if (categories.isNotEmpty)
            SizedBox(
              height: 60,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.pageGutter,
                  AppSpacing.xs,
                  AppSpacing.pageGutter,
                  AppSpacing.xs,
                ),
                children: [
                  for (final c in [null, ...categories])
                    Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: ChoicePill(
                        label: c ?? WorkshopStrings.all,
                        selected: _category == c,
                        onTap: () => setState(() => _category = c),
                      ),
                    ),
                ],
              ),
            ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => ref.refresh(portfolioProvider.future),
              child: body,
            ),
          ),
        ],
      ),
      bottomNavigationBar: BottomActionArea(
        child: AppButton.primary(label: WorkshopStrings.addProject, onPressed: _add),
      ),
    );
  }
}

/// Figma portfolio card: photo, title, category, the options button, and the review state
/// while it is not approved.
class _ProjectCard extends StatelessWidget {
  const _ProjectCard({required this.item, required this.onOptions});

  final PortfolioItem item;
  final VoidCallback onOptions;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      radius: 15,
      padding: EdgeInsets.zero,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Stack(
            children: [
              LayoutBuilder(
                builder: (context, box) => ImageThumb(
                  url: item.photos.firstOrNull?.thumbUrl,
                  size: box.maxWidth,
                  height: 130,
                  radius: 0,
                  icon: Icons.photo_outlined,
                ),
              ),
              if (item.status != 'approved')
                Positioned(
                  left: 8,
                  top: 8,
                  child: StatusBadge(
                    label: item.status == 'rejected'
                        ? WorkshopStrings.rejected
                        : WorkshopStrings.pendingReview,
                    tone: item.status == 'rejected' ? StatusTone.attention : StatusTone.waiting,
                  ),
                ),
            ],
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(10, 8, 6, 6),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item.title,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: type.label.copyWith(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      color: palette.textStrong,
                    ),
                  ),
                  const Spacer(),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          item.categoryName ?? '',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: type.micro.copyWith(color: palette.textSubtle),
                        ),
                      ),
                      SizedBox.square(
                        dimension: 34,
                        child: IconButton.outlined(
                          tooltip: WorkshopStrings.projectOptions,
                          padding: EdgeInsets.zero,
                          style: IconButton.styleFrom(side: BorderSide(color: palette.line)),
                          onPressed: onOptions,
                          icon: Icon(Icons.more_horiz_rounded, size: 18, color: palette.textStrong),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
