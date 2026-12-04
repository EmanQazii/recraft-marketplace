import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

/// One vector layer of an illustration, positioned like Figma does it: as insets from each
/// edge, in fractions of the canvas, plus a small bleed for strokes drawn outside the box.
@immutable
class IllustrationLayer {
  const IllustrationLayer({
    required this.asset,
    required this.insets,
    this.bleed = EdgeInsets.zero,
    this.decorate,
  });

  final String asset;

  /// Distance of each edge from the canvas edge, as a fraction (0.1 = 10%) of the canvas.
  final EdgeInsets insets;

  /// How far the artwork extends past its box, as a fraction of the box itself.
  final EdgeInsets bleed;

  /// Wraps the layer, e.g. in an entrance or idle animation. [index] is the paint order.
  final Widget Function(Widget layer, int index)? decorate;
}

/// Paints [layers] in order over a canvas of [aspectRatio], scaling with the available width.
class LayeredIllustration extends StatelessWidget {
  const LayeredIllustration({super.key, required this.aspectRatio, required this.layers});

  final double aspectRatio;
  final List<IllustrationLayer> layers;

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: aspectRatio,
      child: LayoutBuilder(
        builder: (context, box) {
          final size = box.biggest;
          return Stack(
            clipBehavior: Clip.none,
            children: [
              for (final (index, layer) in layers.indexed)
                Positioned.fromRect(
                  rect: _rectOf(layer, size),
                  child: layer.decorate?.call(_art(layer), index) ?? _art(layer),
                ),
            ],
          );
        },
      ),
    );
  }

  static Widget _art(IllustrationLayer layer) =>
      SvgPicture.asset(layer.asset, fit: BoxFit.fill, excludeFromSemantics: true);

  static Rect _rectOf(IllustrationLayer layer, Size canvas) {
    final i = layer.insets;
    final box = Rect.fromLTRB(
      i.left * canvas.width,
      i.top * canvas.height,
      canvas.width * (1 - i.right),
      canvas.height * (1 - i.bottom),
    );
    final b = layer.bleed;
    return Rect.fromLTRB(
      box.left - b.left * box.width,
      box.top - b.top * box.height,
      box.right + b.right * box.width,
      box.bottom + b.bottom * box.height,
    );
  }
}
