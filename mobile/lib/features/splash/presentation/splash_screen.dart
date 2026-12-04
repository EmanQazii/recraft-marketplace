import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/brand/brand_lockup.dart';
import '../application/startup_controller.dart';

/// Launch screen: on the same warm paper as the welcome screen, a soft disc opens behind the
/// timber mark, the mark pops in, then the wordmark and tagline rise into place while a
/// terracotta thread fills underneath. Leaves when [startupProvider] has an answer.
class SplashScreen extends ConsumerWidget {
  const SplashScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.listen(startupProvider, (_, next) {
      final route = next.value;
      if (route != null) context.go(route);
    });

    final palette = context.palette;
    final type = context.type;

    return Scaffold(
      body: Stack(
        children: [
          Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Stack(
                  alignment: Alignment.center,
                  children: [
                    Entrance.pop(
                      scale: 0.4,
                      duration: AppMotion.slow,
                      curve: AppMotion.emphasized,
                      child: _Disc(color: palette.primary.withValues(alpha: 0.10), size: 132),
                    ),
                    Entrance.pop(
                      delay: AppMotion.staggered(2),
                      scale: 0.6,
                      child: const IdleMotion(bob: 3, child: BrandMark(size: 64)),
                    ),
                  ],
                ),
                const SizedBox(height: AppSpacing.lg),
                Entrance(
                  delay: AppMotion.staggered(5),
                  offset: const Offset(0, 12),
                  child: Text(
                    AppStrings.appName,
                    style: type.brand.copyWith(color: palette.primary, fontSize: 34),
                  ),
                ),
                const SizedBox(height: AppSpacing.xxs),
                Entrance(
                  delay: AppMotion.staggered(7),
                  offset: const Offset(0, 8),
                  child: Text(
                    AppStrings.splashTagline,
                    style: type.caption.copyWith(color: palette.textMuted),
                  ),
                ),
              ],
            ),
          ),
          Positioned(
            left: 0,
            right: 0,
            bottom: AppSpacing.xxl + MediaQuery.paddingOf(context).bottom,
            child: Column(
              children: [
                _Thread(color: palette.accent, track: palette.primary.withValues(alpha: 0.12)),
                const SizedBox(height: AppSpacing.sm),
                Entrance(
                  delay: AppMotion.staggered(9),
                  offset: Offset.zero,
                  child: Text(
                    AppStrings.brandPromise,
                    style: type.caption.copyWith(color: palette.textMuted),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Disc extends StatelessWidget {
  const _Disc({required this.color, required this.size});

  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    decoration: BoxDecoration(color: color, shape: BoxShape.circle),
  );
}

/// A short progress line that fills over the splash's minimum time.
class _Thread extends StatelessWidget {
  const _Thread({required this.color, required this.track});

  final Color color;
  final Color track;

  static const _width = 72.0;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(2),
      child: SizedBox(
        width: _width,
        height: 3,
        child: ColoredBox(
          color: track,
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: 1),
            duration: const Duration(milliseconds: 1900),
            curve: AppMotion.gentle,
            builder: (context, value, _) => FractionallySizedBox(
              alignment: Alignment.centerLeft,
              widthFactor: value,
              child: ColoredBox(color: color),
            ),
          ),
        ),
      ),
    );
  }
}
