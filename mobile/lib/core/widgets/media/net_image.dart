import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../config/app_config.dart';
import '../../theme/theme_context.dart';
import '../feedback/skeleton.dart';

/// A photo from the backend: shimmers while it loads, fades in when ready and shows a
/// quiet placeholder when there is no photo or it fails to load.
class NetImage extends ConsumerWidget {
  const NetImage({
    super.key,
    required this.url,
    this.radius = 0,
    this.fit = BoxFit.cover,
    this.placeholderIcon = Icons.image_outlined,
  });

  final String? url;
  final double radius;
  final BoxFit fit;
  final IconData placeholderIcon;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final source = url;
    final child = source == null
        ? _Placeholder(icon: placeholderIcon)
        : Image.network(
            ref.watch(appConfigProvider).mediaUrl(source),
            fit: fit,
            width: double.infinity,
            height: double.infinity,
            excludeFromSemantics: true,
            frameBuilder: (context, image, frame, synchronous) {
              if (synchronous) return image;
              return AnimatedSwitcher(
                duration: const Duration(milliseconds: 300),
                child: frame == null ? const Skeleton(height: double.infinity, radius: 0) : image,
              );
            },
            errorBuilder: (context, _, _) => _Placeholder(icon: placeholderIcon),
          );
    return ClipRRect(borderRadius: BorderRadius.circular(radius), child: child);
  }
}

class _Placeholder extends StatelessWidget {
  const _Placeholder({required this.icon});

  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return ColoredBox(
      color: palette.highlight,
      child: Center(child: Icon(icon, color: palette.primary.withValues(alpha: 0.6), size: 28)),
    );
  }
}
