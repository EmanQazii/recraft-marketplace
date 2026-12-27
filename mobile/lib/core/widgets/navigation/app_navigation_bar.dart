import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../feedback/count_badge.dart';
import '../icons/app_icon.dart';
import '../surfaces/textures.dart';
import '../surfaces/wood.dart';

/// One destination of [AppNavigationBar].
class NavDestination {
  const NavDestination({required this.label, required this.icon, this.badge = 0});

  final String label;

  /// SVG asset path.
  final String icon;

  /// Unread count shown on the icon; 0 hides it.
  final int badge;
}

/// The bottom navigation as a floating dock: a rust pill with a faint wood grain, set in
/// from the screen edges, with five destinations. A light-oak tile slides under the
/// selected one, whose icon and label turn burnt brown; the others are soft cream. The
/// dock sits in the scaffold's bottom slot, so pages still end above it and nothing is
/// hidden behind it.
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

  /// The dock's rust, a deeper shade of the terracotta accent.
  static const dock = Color(0xFF8C3E22);

  /// Height of the dock itself, without its margins.
  static const _height = AppSizes.navigationHeight;
  static const _inset = 4.0;

  @override
  Widget build(BuildContext context) {
    final radius = BorderRadius.circular(26);
    return SafeArea(
      top: false,
      minimum: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(14, 6, 14, 0),
        child: Center(
          heightFactor: 1,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: dock,
                borderRadius: radius,
                boxShadow: const [
                  BoxShadow(color: Color(0x26302F26), blurRadius: 16, offset: Offset(0, 4)),
                  BoxShadow(color: Color(0x14302F26), blurRadius: 3, offset: Offset(0, 1)),
                ],
              ),
              child: SizedBox(
                height: _height,
                child: Padding(
                  padding: const EdgeInsets.all(_inset),
                  child: LayoutBuilder(
                    builder: (context, box) {
                      final slot = box.maxWidth / destinations.length;
                      return Stack(
                        clipBehavior: Clip.none,
                        children: [
                          // A faint grain over the whole dock, under everything else.
                          Positioned(
                            left: -_inset,
                            top: -_inset,
                            right: -_inset,
                            bottom: -_inset,
                            child: TexturedFill(
                              color: dock,
                              texture: SurfaceTexture.grain,
                              dark: true,
                              ink: dock,
                              strength: 0.6,
                              borderRadius: radius,
                            ),
                          ),
                          // The oak tile, sliding to the selected destination.
                          AnimatedPositioned(
                            duration: AppMotion.medium,
                            curve: AppMotion.emphasized,
                            left: slot * selectedIndex,
                            top: 0,
                            bottom: 0,
                            width: slot,
                            child: const _OakTile(),
                          ),
                          Row(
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
                        ],
                      );
                    },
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
    final ink = selected ? palette.burnt : palette.sheet.withValues(alpha: 0.82);
    return Semantics(
      selected: selected,
      button: true,
      label: '${destination.label}$badge',
      excludeSemantics: true,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(22),
        splashColor: palette.sheet.withValues(alpha: 0.14),
        highlightColor: Colors.transparent,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            AnimatedScale(
              scale: selected ? 1.08 : 1,
              duration: AppMotion.medium,
              curve: AppMotion.spring,
              child: CountBadge(
                count: destination.badge,
                ring: palette.sheet,
                child: AppIcon(destination.icon, size: 22, color: ink),
              ),
            ),
            const SizedBox(height: 3),
            AnimatedDefaultTextStyle(
              duration: AppMotion.fast,
              style: context.type.navLabel.copyWith(
                color: ink,
                fontWeight: selected ? FontWeight.w800 : FontWeight.w600,
              ),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 2),
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Text(destination.label, maxLines: 1, softWrap: false),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _OakTile extends StatelessWidget {
  const _OakTile();

  @override
  Widget build(BuildContext context) {
    final radius = BorderRadius.circular(22);
    return DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: radius,
        boxShadow: const [BoxShadow(color: Color(0x33000000), blurRadius: 4, offset: Offset(0, 1))],
      ),
      child: WoodSurface(cut: WoodCut.chip, seed: 3, borderRadius: radius),
    );
  }
}
