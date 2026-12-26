import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/network/api_exception.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/empty_state.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../../../core/widgets/media/net_image.dart';
import '../../../../core/widgets/navigation/app_back_button.dart';
import '../../domain/common.dart';
import '../../explore_strings.dart';

/// The frame of a detail page: back and actions on top, scrolling [children], and the
/// fixed [bottomBar] (Figma "Fixed bottom actions").
class DetailScaffold extends StatelessWidget {
  const DetailScaffold({
    super.key,
    required this.children,
    this.actions = const [],
    this.bottomBar,
  });

  final List<Widget> children;
  final List<Widget> actions;
  final Widget? bottomBar;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.pageGutter - 4,
                AppSpacing.xs,
                AppSpacing.pageGutter,
                AppSpacing.xs,
              ),
              child: Row(
                children: [
                  const AppBackButton(),
                  const Spacer(),
                  for (final (i, action) in actions.indexed) ...[
                    if (i > 0) const SizedBox(width: AppSpacing.xs),
                    Entrance.pop(delay: AppMotion.staggered(i + 1), child: action),
                  ],
                ],
              ),
            ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.pageGutter,
                  AppSpacing.xs,
                  AppSpacing.pageGutter,
                  AppSpacing.lg,
                ),
                children: [
                  for (final (i, child) in children.indexed)
                    i < 7 ? Entrance(delay: AppMotion.staggered(i), child: child) : child,
                ],
              ),
            ),
          ],
        ),
      ),
      // In the scaffold's bottom slot so snack bars float above the actions.
      bottomNavigationBar: bottomBar,
    );
  }
}

/// Loading and error states of a detail page.
class DetailPlaceholder extends StatelessWidget {
  const DetailPlaceholder({super.key, this.error, this.onRetry});

  final Object? error;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final failure = error;
    if (failure != null) {
      return DetailScaffold(
        children: [
          const SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.cloud_off_outlined,
            title: ExploreStrings.loadFailed,
            message: failure is ApiException ? failure.message : '',
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: onRetry,
            ),
          ),
        ],
      );
    }
    return const DetailScaffold(
      children: [
        Skeleton(height: 230, radius: 15),
        SizedBox(height: AppSpacing.md),
        Skeleton(width: 240, height: 32),
        SizedBox(height: AppSpacing.xs),
        Skeleton(width: 160, height: 24),
        SizedBox(height: AppSpacing.lg),
        Skeleton(height: 110, radius: 12),
      ],
    );
  }
}

/// Figma "Photo gallery": swipe between photos (the next one peeks in), dots below, tap
/// to see a photo full screen with pinch-to-zoom. The first photo continues the card's
/// hero animation.
class PhotoGallery extends StatefulWidget {
  const PhotoGallery({super.key, required this.photos, required this.heroTag});

  final List<Photo> photos;
  final String heroTag;

  @override
  State<PhotoGallery> createState() => _PhotoGalleryState();
}

class _PhotoGalleryState extends State<PhotoGallery> {
  final _pages = PageController(viewportFraction: 0.93);
  int _index = 0;

  @override
  void dispose() {
    _pages.dispose();
    super.dispose();
  }

  void _openFullScreen(int index) {
    Navigator.of(context, rootNavigator: true).push(
      PageRouteBuilder<void>(
        opaque: false,
        barrierColor: Colors.black87,
        pageBuilder: (context, _, _) => _FullScreenPhoto(url: widget.photos[index].url),
        transitionsBuilder: (context, animation, _, child) =>
            FadeTransition(opacity: animation, child: child),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final photos = widget.photos;
    if (photos.isEmpty) {
      return SizedBox(
        height: 230,
        child: Hero(tag: widget.heroTag, child: const NetImage(url: null, radius: 15)),
      );
    }
    return Column(
      children: [
        SizedBox(
          height: 230,
          child: OverflowBox(
            maxWidth: MediaQuery.sizeOf(context).width,
            child: PageView.builder(
              controller: _pages,
              padEnds: false,
              itemCount: photos.length,
              onPageChanged: (i) => setState(() => _index = i),
              itemBuilder: (context, i) {
                final image = NetImage(url: photos[i].url, radius: 15);
                return Padding(
                  padding: EdgeInsets.only(left: i == 0 ? AppSpacing.pageGutter : 5, right: 5),
                  child: GestureDetector(
                    onTap: () => _openFullScreen(i),
                    child: i == 0 ? Hero(tag: widget.heroTag, child: image) : image,
                  ),
                );
              },
            ),
          ),
        ),
        if (photos.length > 1) ...[
          const SizedBox(height: 10),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              for (var i = 0; i < photos.length; i++)
                AnimatedContainer(
                  duration: AppMotion.medium,
                  curve: AppMotion.emphasized,
                  margin: const EdgeInsets.symmetric(horizontal: 3),
                  width: i == _index ? 18 : 6,
                  height: 6,
                  decoration: BoxDecoration(
                    color: i == _index ? palette.primary : palette.line,
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
            ],
          ),
        ],
      ],
    );
  }
}

class _FullScreenPhoto extends StatelessWidget {
  const _FullScreenPhoto({required this.url});

  final String url;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: () => Navigator.pop(context),
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: SafeArea(
          child: InteractiveViewer(
            maxScale: 4,
            child: Center(
              child: NetImage(url: url, fit: BoxFit.contain),
            ),
          ),
        ),
      ),
    );
  }
}

/// A titled block between hairlines ("Material Details", "Description", "Seller").
class DetailSection extends StatelessWidget {
  const DetailSection({super.key, required this.title, required this.child, this.divider = true});

  final String title;
  final Widget child;
  final bool divider;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (divider) Divider(height: 36, thickness: 1, color: palette.line),
        Semantics(
          header: true,
          child: Text(
            title,
            style: context.type.headline.copyWith(fontSize: 22, color: palette.textStrong),
          ),
        ),
        const SizedBox(height: AppSpacing.xs),
        child,
      ],
    );
  }
}

/// Label on the left, value on the right ("Dimensions … 18 × 6 × 2 in").
class FactRows extends StatelessWidget {
  const FactRows({super.key, required this.facts});

  final List<(String, String)> facts;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      children: [
        for (final (label, value) in facts)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: type.bodySmall.copyWith(color: palette.textSubtle)),
                const SizedBox(width: AppSpacing.md),
                Expanded(
                  child: Text(
                    value,
                    textAlign: TextAlign.right,
                    style: type.label.copyWith(color: palette.textStrong),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}

/// Title, price and an availability badge (Figma "Listing identity").
class DetailIdentity extends StatelessWidget {
  const DetailIdentity({
    super.key,
    required this.title,
    required this.price,
    required this.badge,
    this.badgeMuted = false,
  });

  final String title;
  final String price;
  final String badge;
  final bool badgeMuted;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: AppSpacing.md),
        Text(
          title,
          style: type.title.copyWith(fontSize: 30, height: 1.15, color: palette.textStrong),
        ),
        const SizedBox(height: 6),
        Wrap(
          spacing: 10,
          runSpacing: 6,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              price,
              style: type.label.copyWith(
                fontSize: 22,
                fontWeight: FontWeight.w700,
                color: palette.primary,
              ),
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
              decoration: BoxDecoration(
                color: badgeMuted ? palette.highlight : palette.sand,
                borderRadius: BorderRadius.circular(13),
              ),
              child: Text(
                badge,
                style: type.micro.copyWith(fontWeight: FontWeight.w500, color: palette.textStrong),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

/// Figma "Fixed bottom actions": an outlined and a terracotta action side by side.
class DetailActionBar extends StatelessWidget {
  const DetailActionBar({
    super.key,
    required this.secondaryLabel,
    required this.onSecondary,
    required this.primaryLabel,
    required this.onPrimary,
  });

  final String secondaryLabel;
  final VoidCallback? onSecondary;
  final String primaryLabel;
  final VoidCallback? onPrimary;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: palette.background,
        border: Border(top: BorderSide(color: palette.line)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 10, AppSpacing.pageGutter, 10),
          child: Entrance(
            offset: const Offset(0, 30),
            delay: AppMotion.staggered(3),
            child: Row(
              children: [
                Expanded(
                  child: AppButton.secondary(label: secondaryLabel, onPressed: onSecondary),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: AppButton.primary(label: primaryLabel, onPressed: onPrimary),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// A horizontal row of similar items under "More Like This".
class SimilarStrip extends StatelessWidget {
  const SimilarStrip({super.key, required this.children, this.height = 238, this.width = 168});

  final List<Widget> children;
  final double height;
  final double width;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      // Room above for the stacked boards of material cards and below for shadows.
      height: height + 12,
      child: OverflowBox(
        maxWidth: MediaQuery.sizeOf(context).width,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 8, AppSpacing.pageGutter, 4),
          itemCount: children.length,
          separatorBuilder: (_, _) => const SizedBox(width: 12),
          itemBuilder: (context, i) => SizedBox(width: width, child: children[i]),
        ),
      ),
    );
  }
}
