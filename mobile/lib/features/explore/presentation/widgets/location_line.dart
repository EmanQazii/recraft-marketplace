import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../explore_strings.dart';

/// Pin + "Multan · 2.4 km", or "Location not listed".
class LocationLine extends StatelessWidget {
  const LocationLine({super.key, this.city, this.distanceKm, this.size = 11});

  final String? city;
  final double? distanceKm;
  final double size;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final parts = [?city, if (distanceKm != null) Formats.distance(distanceKm!)];
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        AppIcon(AppAssets.iconPin, size: size + 3, color: palette.textStrong),
        const SizedBox(width: 3),
        Flexible(
          child: Text(
            parts.isEmpty ? ExploreStrings.locationNotListed : parts.join(' · '),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: context.type.micro.copyWith(fontSize: size, color: palette.textSubtle),
          ),
        ),
      ],
    );
  }
}
