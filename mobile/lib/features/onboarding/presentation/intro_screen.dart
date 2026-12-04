import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/buttons/app_text_link.dart';
import '../../../core/widgets/feedback/step_progress.dart';
import '../../../core/widgets/layout/brand_header.dart';
import '../onboarding_strings.dart';
import 'widgets/intro_art.dart';

/// Figma "Onboarding 1 · Discover", "2 · Plan" and "3 · Create" as one swipeable carousel.
/// The artwork drifts with the swipe (parallax) while the copy fades, and the progress pills
/// follow the page. Added to the frames: a Skip link, since the intro is only information.
class IntroScreen extends StatefulWidget {
  const IntroScreen({super.key});

  @override
  State<IntroScreen> createState() => _IntroScreenState();
}

class _Slide {
  const _Slide(this.art, this.title, this.body);

  final IntroArt art;
  final String title;
  final String body;
}

class _IntroScreenState extends State<IntroScreen> {
  static const _slides = [
    _Slide(IntroArt.discover, OnboardingStrings.discoverTitle, OnboardingStrings.discoverBody),
    _Slide(IntroArt.plan, OnboardingStrings.planTitle, OnboardingStrings.planBody),
    _Slide(IntroArt.create, OnboardingStrings.createTitle, OnboardingStrings.createBody),
  ];

  final _pages = PageController();
  int _index = 0;

  bool get _isLast => _index == _slides.length - 1;

  @override
  void dispose() {
    _pages.dispose();
    super.dispose();
  }

  void _goTo(int index) => _pages.animateToPage(
    index,
    duration: AppMotion.entrance,
    curve: AppMotion.emphasized,
  );

  void _next() => _isLast ? context.push(AppRoutes.onboardingInterests) : _goTo(_index + 1);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: AppSizes.maxContentWidth),
            child: Column(
              children: [
                const SizedBox(height: AppSpacing.xxs),
                BrandHeader(
                  trailing: AnimatedOpacity(
                    opacity: _isLast ? 0 : 1,
                    duration: AppMotion.fast,
                    child: IgnorePointer(
                      ignoring: _isLast,
                      child: AppTextLink(
                        label: OnboardingStrings.skip,
                        onPressed: () => context.push(AppRoutes.onboardingInterests),
                      ),
                    ),
                  ),
                ),
                Expanded(
                  child: PageView.builder(
                    controller: _pages,
                    itemCount: _slides.length,
                    onPageChanged: (i) => setState(() => _index = i),
                    itemBuilder: (context, i) =>
                        _SlideView(slide: _slides[i], index: i, pages: _pages),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpacing.screenGutter,
                    AppSpacing.sm,
                    AppSpacing.screenGutter,
                    AppSpacing.md,
                  ),
                  child: Column(
                    children: [
                      StepProgress(count: _slides.length, index: _index),
                      const SizedBox(height: 22),
                      Entrance(
                        delay: AppMotion.staggered(6),
                        child: AppButton.primary(
                          label: _isLast ? OnboardingStrings.getStarted : AppStrings.continueLabel,
                          onPressed: _next,
                        ),
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      // Space is kept on the first page so the layout does not jump.
                      AnimatedOpacity(
                        opacity: _index == 0 ? 0 : 1,
                        duration: AppMotion.medium,
                        child: IgnorePointer(
                          ignoring: _index == 0,
                          child: AppButton.secondary(
                            label: AppStrings.back,
                            onPressed: () => _goTo(_index - 1),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SlideView extends StatelessWidget {
  const _SlideView({required this.slide, required this.index, required this.pages});

  final _Slide slide;
  final int index;
  final PageController pages;

  /// How far the artwork lags behind the page, as a share of the swipe.
  static const _parallax = 0.35;

  /// Height kept for the headline and description below the art.
  static const _copyAllowance = 250.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return LayoutBuilder(
      builder: (context, box) => AnimatedBuilder(
        animation: pages,
        builder: (context, child) {
          final page = pages.hasClients && pages.position.haveDimensions
              ? pages.page ?? 0
              : pages.initialPage.toDouble();
          final offset = (page - index).clamp(-1.0, 1.0);
          // Short phones get a smaller picture; if the copy still does not fit (large
          // accessibility text) the slide scrolls rather than clipping.
          final artHeight = (box.maxHeight - _copyAllowance).clamp(110.0, 270.0);
          return SingleChildScrollView(
            child: Column(
              children: [
                SizedBox(height: (box.maxHeight * 0.05).clamp(8, 42)),
                Transform.translate(
                  offset: Offset(offset * box.maxWidth * _parallax, 0),
                  child: SizedBox(
                    height: artHeight,
                    child: AspectRatio(
                      aspectRatio: IntroArt.aspectRatio,
                      child: IntroIllustration(art: slide.art),
                    ),
                  ),
                ),
                const SizedBox(height: AppSpacing.lg),
                Opacity(opacity: 1 - offset.abs(), child: child),
              ],
            ),
          );
        },
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.screenGutter),
          child: Column(
            children: [
              Text(
                slide.title,
                textAlign: TextAlign.center,
                style: type.title.copyWith(color: palette.textStrong, letterSpacing: 0),
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                slide.body,
                textAlign: TextAlign.center,
                style: type.body.copyWith(color: palette.textMuted),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
