import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import '../../constants/app_assets.dart';
import '../../constants/app_strings.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// Olive bar painted under the status bar, so the colour reaches the top of the screen.
class _OliveBar extends StatelessWidget {
  const _OliveBar({required this.height, required this.child});

  final double height;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light.copyWith(statusBarColor: Colors.transparent),
      child: ColoredBox(
        color: context.palette.primary,
        child: SafeArea(
          bottom: false,
          child: SizedBox(height: height, child: child),
        ),
      ),
    );
  }
}

/// Figma "ReCraft / App header": back, centred title and an optional action, for inner
/// screens such as Profile & Settings.
class AppHeaderBar extends StatelessWidget implements PreferredSizeWidget {
  const AppHeaderBar({super.key, required this.title, this.action, this.onBack});

  final String title;
  final Widget? action;
  final VoidCallback? onBack;

  @override
  Size get preferredSize => const Size.fromHeight(AppSizes.appBarHeight);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return _OliveBar(
      height: AppSizes.appBarHeight,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter - 4),
        child: Row(
          children: [
            SizedBox.square(
              dimension: AppSizes.tapTarget,
              child: IconButton(
                tooltip: AppStrings.back,
                onPressed: onBack ?? () => context.pop(),
                icon: AppIcon(AppAssets.iconArrowLeft, size: 22, color: palette.background),
              ),
            ),
            Expanded(
              child: Text(
                title,
                textAlign: TextAlign.center,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: context.type.barTitle.copyWith(color: palette.background),
              ),
            ),
            SizedBox.square(dimension: AppSizes.tapTarget, child: action),
          ],
        ),
      ),
    );
  }
}

/// The header of a tab ("Studio header"): a large title on the left and round actions on
/// the right. The title slides in each time the tab is first built.
class TabHeaderBar extends StatelessWidget implements PreferredSizeWidget {
  const TabHeaderBar({super.key, required this.title, this.actions = const []});

  final String title;
  final List<Widget> actions;

  @override
  Size get preferredSize => const Size.fromHeight(AppSizes.tabBarHeight);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return _OliveBar(
      height: AppSizes.tabBarHeight,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
        child: Row(
          children: [
            Expanded(
              child: Entrance(
                offset: const Offset(-16, 0),
                child: Text(title, style: context.type.tabTitle.copyWith(color: palette.field)),
              ),
            ),
            for (final action in actions) ...[
              const SizedBox(width: AppSpacing.sm),
              Entrance.pop(delay: AppMotion.stagger, child: action),
            ],
          ],
        ),
      ),
    );
  }
}

/// The cream 42 px round button in tab headers (notifications bell).
class HeaderIconButton extends StatelessWidget {
  const HeaderIconButton({
    super.key,
    required this.icon,
    required this.tooltip,
    required this.onPressed,
  });

  final Widget icon;
  final String tooltip;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return PressScale(
      pressedScale: 0.9,
      child: Material(
        color: context.palette.field,
        shape: const CircleBorder(),
        child: InkWell(
          customBorder: const CircleBorder(),
          onTap: onPressed,
          child: Tooltip(
            message: tooltip,
            child: SizedBox.square(dimension: 42, child: Center(child: icon)),
          ),
        ),
      ),
    );
  }
}
