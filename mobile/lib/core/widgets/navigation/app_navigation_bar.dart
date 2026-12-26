import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../feedback/count_badge.dart';
import '../icons/app_icon.dart';

/// One destination of [AppNavigationBar].
class NavDestination {
  const NavDestination({required this.label, required this.icon, this.badge = 0});

  final String label;

  /// SVG asset path.
  final String icon;

  /// Unread count shown on the icon; 0 hides it.
  final int badge;
}

/// Figma "ReBuild / Bottom navigation": five permanent destinations on a light bar. The
/// selected one gets the olive pill (which grows in), a little lift and a bold label.
class AppNavigationBar extends StatelessWidget {
  const AppNavigationBar({
    super.key,
    required this.destinations,
    required this.selectedIndex,
    required this.onSelected,
  });

  final List<NavDestination> destinations;
  final int selectedIndex;
  final ValueChanged<int> onSelected;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: palette.chrome,
        boxShadow: const [
          BoxShadow(color: Color(0x0F302F26), blurRadius: 12, offset: Offset(0, -2)),
        ],
      ),
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: AppSizes.navigationHeight,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 6),
            child: Row(
              children: [
                for (final (i, destination) in destinations.indexed)
                  Expanded(
                    child: _DestinationButton(
                      destination: destination,
                      selected: i == selectedIndex,
                      onTap: () {
                        if (i != selectedIndex) HapticFeedback.selectionClick();
                        onSelected(i);
                      },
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

class _DestinationButton extends StatelessWidget {
  const _DestinationButton({
    required this.destination,
    required this.selected,
    required this.onTap,
  });

  final NavDestination destination;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final badge = destination.badge > 0 ? ', ${destination.badge} unread' : '';
    return Semantics(
      selected: selected,
      button: true,
      label: '${destination.label}$badge',
      excludeSemantics: true,
      child: InkResponse(
        onTap: onTap,
        radius: 32,
        highlightColor: Colors.transparent,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            SizedBox(
              width: 56,
              height: 30,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  AnimatedContainer(
                    duration: AppMotion.medium,
                    curve: AppMotion.emphasized,
                    width: selected ? 56 : 24,
                    height: 30,
                    decoration: BoxDecoration(
                      color: selected ? palette.selection : palette.selection.withValues(alpha: 0),
                      borderRadius: BorderRadius.circular(16),
                    ),
                  ),
                  AnimatedSlide(
                    offset: Offset(0, selected ? -0.04 : 0),
                    duration: AppMotion.medium,
                    curve: AppMotion.spring,
                    child: AnimatedScale(
                      scale: selected ? 1.06 : 1,
                      duration: AppMotion.medium,
                      curve: AppMotion.spring,
                      child: CountBadge(
                        count: destination.badge,
                        child: AppIcon(
                          destination.icon,
                          color: selected ? palette.primaryDeep : palette.textMuted,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 4),
            AnimatedDefaultTextStyle(
              duration: AppMotion.fast,
              style: context.type.navLabel.copyWith(
                color: selected ? palette.primaryDeep : palette.textSubtle,
                fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              ),
              child: Text(destination.label, maxLines: 1),
            ),
          ],
        ),
      ),
    );
  }
}
