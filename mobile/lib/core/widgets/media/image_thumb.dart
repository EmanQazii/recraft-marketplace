import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import 'net_image.dart';

/// A thumbnail from a URL, or a quiet placeholder with [icon] when there is none. Square
/// unless [height] is given.
class ImageThumb extends StatelessWidget {
  const ImageThumb({
    super.key,
    required this.url,
    required this.size,
    this.radius = 10,
    this.icon = Icons.image_outlined,
    this.height,
  });

  final String? url;
  final double size;
  final double radius;
  final IconData icon;
  final double? height;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return SizedBox(
      width: size,
      height: height ?? size,
      child: url == null
          ? DecoratedBox(
              decoration: BoxDecoration(
                color: palette.highlight,
                borderRadius: BorderRadius.circular(radius),
              ),
              child: Icon(icon, color: palette.textSubtle),
            )
          : NetImage(url: url, radius: radius),
    );
  }
}
