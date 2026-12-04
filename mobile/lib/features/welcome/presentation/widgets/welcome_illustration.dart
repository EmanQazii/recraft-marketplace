import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/widgets/layered_illustration.dart';

/// The "reuse still life" from Figma (node 31:7918, 337 x 260): timber offcuts, a stool with
/// a potted olive, tiles and tools. Layers drop in one after another, then the plant sways.
class WelcomeIllustration extends StatelessWidget {
  const WelcomeIllustration({super.key, this.startDelay = Duration.zero});

  final Duration startDelay;

  static const aspectRatio = 337 / 260;

  // Insets are the Figma inset percentages (top, right, bottom, left) / 100.
  static EdgeInsets _inset(double top, double right, double bottom, double left) =>
      EdgeInsets.fromLTRB(left / 100, top / 100, right / 100, bottom / 100);

  @override
  Widget build(BuildContext context) {
    Widget dropIn(Widget layer, int index) => Entrance(
      delay: AppMotion.staggered(index, start: startDelay),
      offset: const Offset(0, -14),
      curve: AppMotion.spring,
      child: layer,
    );

    final layers = <IllustrationLayer>[
      IllustrationLayer(
        asset: AppAssets.organicBackdrop,
        insets: _inset(10.05, 7.08, 9.52, 8.07),
        decorate: (layer, _) => Entrance.pop(delay: startDelay, scale: 0.7, child: layer),
      ),
      IllustrationLayer(
        asset: AppAssets.furniture,
        insets: _inset(51.11, 33.23, 14.23, 31.16),
        bleed: _inset(0.67, 0.5, 0.67, 0.5),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.tallOffcut,
        insets: _inset(38.46, 71.81, 15.38, 11.28),
        bleed: _inset(0.46, 0.97, 0.46, 0.97),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.middleOffcut,
        insets: _inset(47.69, 68.25, 14.23, 20.47),
        bleed: _inset(0.56, 1.45, 0.56, 1.45),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.shortOffcut,
        insets: _inset(61.15, 78.64, 11.54, 8.01),
        bleed: _inset(0.77, 1.22, 0.77, 1.22),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.oliveBranches,
        insets: _inset(7.69, 31.16, 53.46, 38.94),
        bleed: _inset(0.35, 0.58, 0.64, 0.35),
        decorate: (layer, index) => dropIn(
          IdleMotion(period: const Duration(seconds: 5), bob: 0, swayDegrees: 2.5, child: layer),
          index,
        ),
      ),
      IllustrationLayer(
        asset: AppAssets.terracottaPot,
        insets: _inset(40.38, 41.54, 42.01, 43.92),
        bleed: _inset(1.53, 1.24, 1.31, 1.25),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.bottomTile,
        insets: _inset(77.31, 9.5, 7.69, 64.69),
        bleed: _inset(1.28, 0.57, 1.28, 0.57),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.middleTile,
        insets: _inset(75, 10.98, 10.77, 64.99),
        bleed: _inset(1.35, 0.62, 1.35, 0.62),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.patternedTopTile,
        insets: _inset(71.92, 11.28, 14.23, 66.47),
        bleed: _inset(1.53, 0.73, 1.39, 0.73),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.handPlane,
        insets: _inset(78.08, 43.62, 6.92, 34.42),
        bleed: _inset(0, 0.74, 1.41, 0.74),
        decorate: dropIn,
      ),
      IllustrationLayer(
        asset: AppAssets.paintBrush,
        insets: _inset(79.62, 28.19, 7.31, 56.23),
        bleed: _inset(1.32, 0.86, 1.47, 0.95),
        decorate: dropIn,
      ),
    ];

    return LayeredIllustration(aspectRatio: aspectRatio, layers: layers);
  }
}
