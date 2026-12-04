import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/widgets/layered_illustration.dart';
import '../../onboarding_assets.dart';

/// The three introduction still lifes (Figma "Discover", "Plan", "Create"; 337 x 270).
/// The backdrop opens first, the objects drop in one by one, and plants keep swaying.
enum IntroArt {
  discover,
  plan,
  create;

  static const aspectRatio = 337 / 270;
}

class IntroIllustration extends StatelessWidget {
  const IntroIllustration({super.key, required this.art});

  final IntroArt art;

  // Figma inset percentages (top, right, bottom, left) / 100.
  static EdgeInsets _i(double top, double right, double bottom, double left) =>
      EdgeInsets.fromLTRB(left / 100, top / 100, right / 100, bottom / 100);

  // Figma bleed percentages: (vertical, horizontal) or (top, right, bottom, left).
  static EdgeInsets _b(double a, double b, [double? c, double? d]) =>
      c == null ? _i(a, b, a, b) : _i(a, b, c, d!);

  @override
  Widget build(BuildContext context) {
    IllustrationLayer backdrop(String asset, EdgeInsets insets) => IllustrationLayer(
      asset: asset,
      insets: insets,
      decorate: (layer, _) => Entrance.pop(scale: 0.7, child: layer),
    );

    IllustrationLayer piece(String asset, EdgeInsets insets, [EdgeInsets? bleed]) =>
        IllustrationLayer(
          asset: asset,
          insets: insets,
          bleed: bleed ?? EdgeInsets.zero,
          decorate: (layer, index) => Entrance(
            delay: AppMotion.staggered(index),
            offset: const Offset(0, -14),
            curve: AppMotion.spring,
            child: layer,
          ),
        );

    IllustrationLayer plant(String asset, EdgeInsets insets, [EdgeInsets? bleed]) =>
        IllustrationLayer(
          asset: asset,
          insets: insets,
          bleed: bleed ?? EdgeInsets.zero,
          decorate: (layer, index) => Entrance(
            delay: AppMotion.staggered(index),
            offset: const Offset(0, -14),
            curve: AppMotion.spring,
            child: IdleMotion(
              period: const Duration(seconds: 5),
              bob: 0,
              swayDegrees: 2.5,
              phase: index / 10,
              child: layer,
            ),
          ),
        );

    final layers = switch (art) {
      IntroArt.discover => [
        backdrop(OnboardingAssets.discover('backdrop'), _i(13.65, 6.41, 8.24, 6.44)),
        piece(
          OnboardingAssets.discover('rear_timber_board'),
          _i(27.78, 71.51, 19.63, 11.28),
          _b(0.39, 0.95),
        ),
        piece(
          OnboardingAssets.discover('upright_timber_board'),
          _i(38.52, 66.77, 17.78, 22.26),
          _b(0.47, 1.49),
        ),
        piece(
          OnboardingAssets.discover('short_timber_board'),
          _i(58.15, 77.74, 14.07, 8.31),
          _b(0.73, 1.17),
        ),
        piece(
          OnboardingAssets.discover('rear_marble_slab'),
          _i(22.96, 40.36, 28.15, 43.03),
          _b(0.38, 0.89),
        ),
        piece(
          OnboardingAssets.discover('front_marble_slab'),
          _i(33.33, 51.04, 21.11, 32.64),
          _b(0.41, 0.91),
        ),
        plant(
          OnboardingAssets.discover('botanical_sprig'),
          _i(8.52, 14.84, 45.93, 61.42),
          _b(0.28, 0.44, 0.55, 0.44),
        ),
        piece(
          OnboardingAssets.discover('vase'),
          _i(49.54, 19.29, 21.32, 65.16),
          _b(0.7, 1.14, 0.76, 1.14),
        ),
        piece(
          OnboardingAssets.discover('bottom_tile'),
          _i(77.41, 51.34, 10, 24.33),
          _b(1.47, 0.61),
        ),
        piece(
          OnboardingAssets.discover('middle_tile'),
          _i(74.44, 52.82, 12.96, 23.44),
          _b(1.47, 0.63),
        ),
        piece(
          OnboardingAssets.discover('patterned_top_tile'),
          _i(70.74, 51.34, 16.3, 24.63),
          _b(1.71, 0.74, 1.43, 0.74),
        ),
        piece(
          OnboardingAssets.discover('wooden_tray'),
          _i(77.33, 26.2, 9.85, 48.73),
          _b(1.44, 0.59, 1.59, 0.6),
        ),
      ],
      IntroArt.plan => [
        backdrop(OnboardingAssets.plan('backdrop'), _i(10.42, 6.85, 8.67, 6.68)),
        plant(
          OnboardingAssets.plan('sprig'),
          _i(12.59, 64.39, 56.3, 20.18),
          _b(0.6, 1.33, 0.77, 1.02),
        ),
        piece(
          OnboardingAssets.plan('table_legs'),
          _i(33.33, 20.18, 37.04, 52.82),
          _b(0.63, 0.55, 1.31, 0.55),
        ),
        piece(
          OnboardingAssets.plan('table_apron'),
          _i(36.3, 25.82, 47.41, 56.08),
          _b(1.14, 0.82, 0.96, 0.82),
        ),
        piece(OnboardingAssets.plan('tabletop'), _i(26.67, 18.99, 58.89, 51.04), _b(1.28, 0.5)),
        piece(
          OnboardingAssets.plan('stretcher'),
          _i(61.85, 14.54, 22.96, 79.82),
          _b(1.17, 2.37, 1.1, 2.37),
        ),
        piece(
          OnboardingAssets.plan('planning_paper'),
          _i(39.63, 47.77, 17.04, 12.76),
          _b(0.38, 0, 0, 0.34),
        ),
        piece(
          OnboardingAssets.plan('measuring_tape'),
          _i(29.77, 48.37, 59.94, 32.91),
          _b(1.62, 0.82, 1.62, 0.71),
        ),
        piece(
          OnboardingAssets.plan('wood_swatch'),
          _i(65.93, 29.38, 21.11, 52.52),
          _b(1.29, 0.74),
        ),
        piece(
          OnboardingAssets.plan('ceramic_swatch'),
          _i(72.59, 22.55, 16.3, 62.02),
          _b(1.5, 0.87),
        ),
        piece(
          OnboardingAssets.plan('measuring_square'),
          _i(63.33, 49.85, 12.96, 23.15),
          _b(0.7, 0.49),
        ),
        piece(
          OnboardingAssets.plan('pencil'),
          _i(59.26, 77.45, 17.04, 13.95),
          _b(0.69, 1.21, 0.55, 1.67),
        ),
      ],
      IntroArt.create => [
        backdrop(OnboardingAssets.create('backdrop'), _i(9.14, 6.1, 9.63, 5.84)),
        piece(OnboardingAssets.create('craftsman'), _i(11.56, 42.43, 10.87, 23.41)),
        piece(
          OnboardingAssets.create('workbench'),
          _i(62.96, 12.46, 11.11, 42.14),
          _b(0.86, 0.42),
        ),
        piece(
          OnboardingAssets.create('side_table'),
          _i(45.63, 28.49, 32.59, 48.07),
          _b(1.11, 0.82, 1.02, 0.82),
        ),
        piece(
          OnboardingAssets.create('sanding_block'),
          _i(44.44, 37.39, 50.74, 54.9),
          _b(3.85, 0, 0, 1.92),
        ),
        piece(
          OnboardingAssets.create('bench_tools'),
          _i(64.07, 17.51, 31.48, 72.7),
          _b(0, 1.36, 3.75, 0),
        ),
        piece(OnboardingAssets.create('working_hands'), _i(43.45, 38.68, 46.3, 42.43)),
        plant(OnboardingAssets.create('plant'), _i(31.85, 10.98, 34.62, 74.78)),
      ],
    };

    return LayeredIllustration(aspectRatio: IntroArt.aspectRatio, layers: layers);
  }
}
