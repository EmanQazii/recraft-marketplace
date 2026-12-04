import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/brand/brand_lockup.dart';
import '../../../core/widgets/buttons/app_button.dart';
import 'widgets/welcome_illustration.dart';

/// First screen for signed-out users (Figma "ReCraft · Welcome", node 31:7986).
///
/// Figma places everything on a fixed 393 x 852 frame. Here the same order and spacing is
/// two groups, the story on top and the actions at the bottom, with any spare height between
/// them. Short phones scroll; tablets keep a centred column.
class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, viewport) => SingleChildScrollView(
            child: Center(
              child: ConstrainedBox(
                constraints: BoxConstraints(
                  minHeight: viewport.maxHeight,
                  maxWidth: AppSizes.maxContentWidth,
                ),
                child: const Padding(
                  padding: EdgeInsets.symmetric(horizontal: AppSpacing.screenGutter),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [_Story(), _Actions()],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Brand, illustration, headline and description.
class _Story extends StatelessWidget {
  const _Story();

  // Gaps measured from the Figma frame.
  static const _brandToArt = 32.0;
  static const _artToMessage = 27.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      children: [
        const SizedBox(height: AppSpacing.sm),
        const Entrance.pop(child: BrandLockup()),
        const SizedBox(height: _brandToArt),
        const _BleedingArt(),
        const SizedBox(height: _artToMessage),
        Entrance(
          delay: AppMotion.staggered(6),
          child: Text(
            AppStrings.welcomeHeadline,
            textAlign: TextAlign.center,
            style: type.display.copyWith(color: palette.textStrong),
          ),
        ),
        const SizedBox(height: AppSpacing.md),
        Entrance(
          delay: AppMotion.staggered(8),
          child: Text(
            AppStrings.welcomeBody,
            textAlign: TextAlign.center,
            style: type.body.copyWith(color: palette.textMuted),
          ),
        ),
      ],
    );
  }
}

/// Get Started, Log In and the brand promise.
class _Actions extends StatelessWidget {
  const _Actions();

  static const _actionsToPromise = 37.0;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.xl),
      child: Column(
        children: [
          Entrance(
            delay: AppMotion.staggered(10),
            child: AppButton.primary(
              label: AppStrings.getStarted,
              onPressed: () => context.push(AppRoutes.register),
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          Entrance(
            delay: AppMotion.staggered(11),
            child: AppButton.secondary(
              label: AppStrings.logIn,
              onPressed: () => context.push(AppRoutes.login),
            ),
          ),
          const SizedBox(height: _actionsToPromise),
          Entrance(
            delay: AppMotion.staggered(13),
            offset: Offset.zero,
            child: Text(
              AppStrings.brandPromise,
              textAlign: TextAlign.center,
              style: context.type.caption.copyWith(color: palette.textMuted),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
        ],
      ),
    );
  }
}

/// The illustration, extending [_bleed] past the text column on both sides
/// (Figma: art at x 28, 337 wide; text at x 36, 321 wide).
class _BleedingArt extends StatelessWidget {
  const _BleedingArt();

  static const _bleed = AppSpacing.xs;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, column) {
        final width = column.maxWidth + _bleed * 2;
        return SizedBox(
          height: width / WelcomeIllustration.aspectRatio,
          child: OverflowBox(
            minWidth: width,
            maxWidth: width,
            child: const WelcomeIllustration(startDelay: AppMotion.stagger),
          ),
        );
      },
    );
  }
}
