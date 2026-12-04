import 'package:flutter/material.dart';

import '../../../../core/widgets/layered_illustration.dart';
import '../../domain/interest.dart';
import '../../onboarding_assets.dart';

/// The 56 px illustration of each interest (Figma "Editable interest illustrations").
class InterestArt extends StatelessWidget {
  const InterestArt(this.interest, {super.key});

  final Interest interest;

  static EdgeInsets _i(double top, double right, double bottom, double left) =>
      EdgeInsets.fromLTRB(left / 100, top / 100, right / 100, bottom / 100);

  static IllustrationLayer _layer(String name, EdgeInsets insets, EdgeInsets bleed) =>
      IllustrationLayer(asset: OnboardingAssets.interest(name), insets: insets, bleed: bleed);

  @override
  Widget build(BuildContext context) {
    final layers = switch (interest) {
      Interest.findMaterials => [
        _layer('materials', _i(8.26, 5.36, 8.26, 5.36), _i(0.69, 0.65, 0.69, 0.65)),
      ],
      Interest.finishedProducts => [
        _layer('wooden_stool', _i(42.44, 5.36, 7.55, 51.61), _i(1.16, 1.35, 1.16, 1.35)),
        _layer('terracotta_vase', _i(7.55, 49.38, 10.88, 5.36), _i(0.71, 1.28, 0.71, 1.28)),
      ],
      Interest.hireCraftsman => [
        _layer('craftsman', _i(5.36, 6.98, 5.36, 6.98), _i(2.64, 0.69, 0.66, 2.06)),
      ],
      Interest.sellSurplus => [
        _layer('surplus', _i(12.5, 5.36, 12.5, 5.36), _i(0.79, 0.67, 0.79, 0.67)),
      ],
      Interest.offerServices => [
        _layer('chisel', _i(7.74, 16.07, 8.93, 8.78), _i(0.71, 0.79, 0.71, 0.79)),
        _layer('paintbrush', _i(5.36, 6.55, 6.4, 6.55), _i(0.67, 0.68, 0.68, 0.68)),
        _layer('botanical_leaf', _i(60.12, 10.12, 5.36, 54.17), _i(0, 2, 2.07, 2)),
      ],
    };
    return LayeredIllustration(aspectRatio: 1, layers: layers);
  }
}
