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
/// fixed [bottomBar].
///
/// With a [gallery] the photos run edge to edge at the top with back and the actions
/// floating over them, and the content rises over the photos on a rounded sheet.
class DetailScaffold extends StatelessWidget {
  const DetailScaffold({
    super.key,
    required this.children,
    this.actions = const [],
    this.bottomBar,
    this.gallery,
    this.sheet = true,
  });

  final List<Widget> children;
  final List<Widget> actions;
  final Widget? bottomBar;
  final Widget? gallery;

  /// Lay the content on a rounded sheet over the bottom of the [gallery]; off when the
  /// gallery draws its own overlap (the craftsman's portrait).
  final bool sheet;

  @override
  Widget build(BuildContext context) {
    final gallery = this.gallery;
    if (gallery != null) return _bleed(context, gallery);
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

  Widget _bleed(BuildContext context, Widget gallery) {
    final palette = context.palette;
    Widget floating(Widget child) => DecoratedBox(
      decoration: BoxDecoration(
        color: palette.surface.withValues(alpha: 0.94),
        shape: BoxShape.circle,
        boxShadow: const [BoxShadow(color: Color(0x1F302F26), blurRadius: 4, offset: Offset(0, 1))],
      ),
      child: child,
    );
    return Scaffold(
      body: Stack(
        children: [
          ListView(
            padding: EdgeInsets.zero,
            children: [
              gallery,
              // The sheet overlaps the bottom of the photos.
              Transform.translate(
                offset: Offset(0, sheet ? -20 : 0),
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: palette.background,
                    borderRadius: const BorderRadius.vertical(top: Radius.circular(AppRadii.lg)),
                  ),
                  child: Padding(
                    padding: EdgeInsets.fromLTRB(
                      AppSpacing.pageGutter,
                      sheet ? 22 : 0,
                      AppSpacing.pageGutter,
                      AppSpacing.lg,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        for (final (i, child) in children.indexed)
                          i < 7 ? Entrance(delay: AppMotion.staggered(i), child: child) : child,
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          SafeArea(
            bottom: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, AppSpacing.xs, 12, 0),
              child: Row(
                children: [
                  floating(const AppBackButton()),
                  const Spacer(),
                  for (final (i, action) in actions.indexed) ...[
                    if (i > 0) const SizedBox(width: AppSpacing.xs),
                    Entrance.pop(delay: AppMotion.staggered(i + 1), child: floating(action)),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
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
  const PhotoGallery({super.key, required this.photos, required this.heroTag, this.bleed = false});

  final List<Photo> photos;
  final String heroTag;

  /// Edge to edge and taller, with a "1 of 4" counter instead of dots (for
  /// [DetailScaffold.gallery]).
  final bool bleed;

  @override
  State<PhotoGallery> createState() => _PhotoGalleryState();
}

class _PhotoGalleryState extends State<PhotoGallery> {
  late final _pages = PageController(viewportFraction: widget.bleed ? 1 : 0.93);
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
    if (widget.bleed) return _bleed(context, photos);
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

  Widget _bleed(BuildContext context, List<Photo> photos) {
    final palette = context.palette;
    final height = MediaQuery.paddingOf(context).top + 300;
    if (photos.isEmpty) {
      return SizedBox(
        height: height,
        child: Hero(tag: widget.heroTag, child: const NetImage(url: null)),
      );
    }
    return SizedBox(
      height: height,
      child: Stack(
        fit: StackFit.expand,
        children: [
          PageView.builder(
            controller: _pages,
            itemCount: photos.length,
            onPageChanged: (i) => setState(() => _index = i),
            itemBuilder: (context, i) {
              final image = NetImage(url: photos[i].url);
              return GestureDetector(
                onTap: () => _openFullScreen(i),
                child: i == 0 ? Hero(tag: widget.heroTag, child: image) : image,
              );
            },
          ),
          if (photos.length > 1)
            Positioned(
              right: AppSpacing.md,
              bottom: 36,
              child: Container(
                height: 24,
                padding: const EdgeInsets.symmetric(horizontal: 9),
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: palette.textStrong.withValues(alpha: 0.72),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  ExploreStrings.photoCount(_index + 1, photos.length),
                  style: context.type.micro.copyWith(
                    fontWeight: FontWeight.w600,
                    color: palette.surface,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                ),
              ),
            ),
        ],
      ),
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

/// A titled block ("Material Details", "Description", "Seller"), set apart by space
/// rather than hairlines. [divider] off removes the space above.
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
        if (divider) const SizedBox(height: 26),
        Semantics(
          header: true,
          child: Text(title, style: context.type.headline.copyWith(color: palette.textStrong)),
        ),
        const SizedBox(height: 10),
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
            padding: const EdgeInsets.symmetric(vertical: 5),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: type.bodySmall.copyWith(color: palette.textMuted)),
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

/// Facts as small tiles, two to a row: a quiet label over a bold value.
class FactTiles extends StatelessWidget {
  const FactTiles({super.key, required this.facts, this.tile});

  final List<(String, String)> facts;

  /// Tile colour; the raised surface by default.
  final Color? tile;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return LayoutBuilder(
      builder: (context, box) {
        final width = (box.maxWidth - AppSpacing.xs) / 2;
        return Wrap(
          spacing: AppSpacing.xs,
          runSpacing: AppSpacing.xs,
          children: [
            for (final (label, value) in facts)
              Container(
                width: width,
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                decoration: BoxDecoration(
                  color: tile ?? palette.surface,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      label,
                      style: type.micro.copyWith(fontSize: 11, color: palette.textSubtle),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      value,
                      style: type.label.copyWith(
                        fontWeight: FontWeight.w700,
                        color: palette.textStrong,
                        fontFeatures: const [FontFeature.tabularFigures()],
                      ),
                    ),
                  ],
                ),
              ),
          ],
        );
      },
    );
  }
}

/// A tinted panel that groups a section (the material's specifications on timber tint).
class DetailPanel extends StatelessWidget {
  const DetailPanel({
    super.key,
    required this.title,
    required this.child,
    this.color,
    this.leading,
  });

  final String title;
  final Widget child;
  final Color? color;
  final Widget? leading;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      margin: const EdgeInsets.only(top: 22),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: color ?? palette.timberTint,
        borderRadius: BorderRadius.circular(AppRadii.card),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              if (leading != null) ...[leading!, const SizedBox(width: AppSpacing.xs)],
              Expanded(
                child: Semantics(
                  header: true,
                  child: Text(
                    title,
                    style: context.type.cardTitle.copyWith(color: palette.textStrong),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          child,
        ],
      ),
    );
  }
}

/// Who sells or makes the item: an initials tile, the name and a line or two about them.
class PartyCard extends StatelessWidget {
  const PartyCard({super.key, required this.name, this.lines = const []});

  final String name;
  final List<Widget> lines;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final initials = name
        .trim()
        .split(RegExp(r'\s+'))
        .where((w) => w.isNotEmpty)
        .take(2)
        .map((w) => w[0].toUpperCase())
        .join();
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(AppRadii.card),
        boxShadow: AppShadows.soft,
      ),
      child: Row(
        children: [
          Container(
            width: 48,
            height: 48,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: palette.primaryDeep,
              borderRadius: BorderRadius.circular(14),
            ),
            child: Text(
              initials,
              style: context.type.label.copyWith(
                fontSize: 15,
                fontWeight: FontWeight.w700,
                color: palette.sheet,
              ),
            ),
          ),
          const SizedBox(width: AppSpacing.sm),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name, style: context.type.cardTitle.copyWith(color: palette.textStrong)),
                for (final line in lines) ...[const SizedBox(height: 3), line],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// The name, an optional eyebrow (material type or category), the price and the stock.
class DetailIdentity extends StatelessWidget {
  const DetailIdentity({
    super.key,
    required this.title,
    required this.price,
    required this.badge,
    this.badgeMuted = false,
    this.eyebrow,
    this.eyebrowColor,
  });

  final String title;

  /// "PKR 180 / piece": anything after " / " is set small as the unit.
  final String price;
  final String badge;
  final bool badgeMuted;
  final String? eyebrow;
  final Color? eyebrowColor;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final split = price.indexOf(' / ');
    final amount = split < 0 ? price : price.substring(0, split);
    final unit = split < 0 ? null : price.substring(split);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (eyebrow != null) ...[
          Text(
            eyebrow!,
            style: type.note.copyWith(
              fontWeight: FontWeight.w600,
              color: eyebrowColor ?? palette.textSubtle,
            ),
          ),
          const SizedBox(height: 6),
        ],
        Text(title, style: type.tabTitle.copyWith(letterSpacing: -0.36, color: palette.textStrong)),
        const SizedBox(height: 10),
        Wrap(
          spacing: 12,
          runSpacing: 6,
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text.rich(
              TextSpan(
                children: [
                  TextSpan(text: amount),
                  if (unit != null)
                    TextSpan(
                      text: unit,
                      style: type.bodySmall.copyWith(
                        fontWeight: FontWeight.w500,
                        color: palette.textSubtle,
                      ),
                    ),
                ],
              ),
              style: type.price.copyWith(fontSize: 26, height: 32 / 26, color: palette.accent),
            ),
            if (badgeMuted)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: palette.tonal,
                  borderRadius: BorderRadius.circular(AppRadii.pill),
                ),
                child: Text(
                  badge,
                  style: type.micro.copyWith(fontWeight: FontWeight.w600, color: palette.textMuted),
                ),
              )
            else
              Text(
                badge,
                style: type.note.copyWith(fontWeight: FontWeight.w700, color: palette.success),
              ),
          ],
        ),
      ],
    );
  }
}

/// The fixed bottom actions: a tonal and a terracotta action side by side.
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
        color: palette.surface,
        boxShadow: const [
          BoxShadow(color: Color(0x14302F26), blurRadius: 16, offset: Offset(0, -4)),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 12, AppSpacing.pageGutter, 12),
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
