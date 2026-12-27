import 'dart:ui' show lerpDouble;

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/brand/brand_lockup.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/surfaces/wood.dart';
import 'widgets/welcome_illustration.dart';

/// First screen for signed-out users, played as one short scene on light-oak wood:
///
/// 1. the ReCraft lockup large in the middle, with the tagline and a loading line filling;
/// 2. the lockup rises to the top while the cream sheet slides up under it;
/// 3. the loading line, which never moves, grows into Get Started, the illustration drops
///    in, then the headline, Log In and the brand promise arrive.
///
/// A tap anywhere skips to the end, and with reduced motion the screen opens finished. Short
/// phones scroll the sheet; tablets keep a centred column.
class WelcomeScreen extends StatefulWidget {
  const WelcomeScreen({super.key});

  @override
  State<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends State<WelcomeScreen> with SingleTickerProviderStateMixin {
  late final _scene = AnimationController(vsync: this, duration: const Duration(milliseconds: 2400))
    ..addListener(_watchArt);

  /// The illustration is built when the lockup has moved away, so its layers drop in then.
  bool _artOn = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _scene.value = 1;
    } else if (_scene.isDismissed) {
      _scene.forward();
    }
  }

  void _watchArt() {
    if (!_artOn && _scene.value >= 0.5) setState(() => _artOn = true);
  }

  void _skip() {
    if (_scene.isAnimating) _scene.value = 1;
  }

  @override
  void dispose() {
    _scene.dispose();
    super.dispose();
  }

  /// Progress of the stretch [begin]..[end] of the scene, eased.
  double _part(double begin, double end, [Curve curve = const Cubic(0.2, 0.8, 0.2, 1)]) =>
      curve.transform(((_scene.value - begin) / (end - begin)).clamp(0.0, 1.0));

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final media = MediaQuery.of(context);
    return Scaffold(
      body: GestureDetector(
        behavior: HitTestBehavior.translucent,
        onTap: _skip,
        child: WoodSurface(
          child: LayoutBuilder(
            builder: (context, box) => AnimatedBuilder(
              animation: _scene,
              builder: (context, _) {
                final h = box.maxHeight;
                final rise = _part(0.36, 0.58);
                final sheetIn = _part(0.40, 0.62);
                final slide = (1 - sheetIn) * h * 0.7;
                final lockTop = lerpDouble(h * 0.40 - 20, media.padding.top + 18, rise)!;
                final tagline = _part(0.06, 0.18) * (1 - _part(0.34, 0.42, Curves.linear));
                return Stack(
                  children: [
                    Column(
                      children: [
                        SizedBox(height: media.padding.top + 18 + 40 + 8),
                        Expanded(
                          child: Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 12),
                            child: _artOn ? const _Art() : const SizedBox.expand(),
                          ),
                        ),
                        ConstrainedBox(
                          constraints: BoxConstraints(maxHeight: h * 0.66),
                          child: Transform.translate(
                            offset: Offset(0, slide),
                            child: _Sheet(scene: this, slide: slide),
                          ),
                        ),
                      ],
                    ),
                    Positioned(
                      top: lockTop,
                      left: 0,
                      right: 0,
                      child: Center(
                        child: Transform.scale(
                          scale: lerpDouble(1.6, 1, rise),
                          child: const BrandLockup(),
                        ),
                      ),
                    ),
                    if (tagline > 0)
                      Positioned(
                        top: h * 0.40 + 52,
                        left: AppSpacing.screenGutter,
                        right: AppSpacing.screenGutter,
                        child: Opacity(
                          opacity: tagline,
                          child: Transform.translate(
                            offset: Offset(0, (1 - tagline) * 6),
                            child: Text(
                              AppStrings.welcomeTagline,
                              textAlign: TextAlign.center,
                              style: type.label.copyWith(color: palette.burnt),
                            ),
                          ),
                        ),
                      ),
                  ],
                );
              },
            ),
          ),
        ),
      ),
    );
  }
}

/// The illustration, as large as the space between the lockup and the sheet allows.
class _Art extends StatelessWidget {
  const _Art();

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, box) {
        if (box.maxHeight < 72) return const SizedBox.shrink();
        return const Center(
          child: AspectRatio(
            aspectRatio: WelcomeIllustration.aspectRatio,
            child: WelcomeIllustration(),
          ),
        );
      },
    );
  }
}

/// The cream sheet: headline, description, Get Started (grown from the loading line), Log In
/// and the promise.
class _Sheet extends StatelessWidget {
  const _Sheet({required this.scene, required this.slide});

  final _WelcomeScreenState scene;

  /// How far the sheet is still below its place; the loading line is held against it.
  final double slide;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final bottom = MediaQuery.paddingOf(context).bottom;

    Widget arrive(double begin, double end, Widget child, {double lift = 10}) {
      final t = scene._part(begin, end);
      return IgnorePointer(
        ignoring: t < 1,
        child: Opacity(
          opacity: t,
          child: Transform.translate(offset: Offset(0, (1 - t) * lift), child: child),
        ),
      );
    }

    return WoodSheet(
      child: SingleChildScrollView(
        clipBehavior: Clip.none,
        padding: EdgeInsets.fromLTRB(
          AppSpacing.screenGutter,
          28,
          AppSpacing.screenGutter,
          AppSpacing.md + bottom,
        ),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: AppSizes.maxContentWidth),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                arrive(
                  0.56,
                  0.70,
                  Text(
                    AppStrings.welcomeHeadline,
                    textAlign: TextAlign.center,
                    style: type.title.copyWith(color: palette.textStrong),
                  ),
                ),
                const SizedBox(height: 10),
                arrive(
                  0.60,
                  0.74,
                  Text(
                    AppStrings.welcomeBody,
                    textAlign: TextAlign.center,
                    style: type.body.copyWith(color: palette.textMuted),
                  ),
                ),
                const SizedBox(height: AppSpacing.lg),
                Transform.translate(
                  offset: Offset(0, -slide),
                  child: _GetStarted(
                    fill: scene._part(0.02, 0.36, Curves.easeInOut),
                    grow: scene._part(0.60, 0.74),
                  ),
                ),
                const SizedBox(height: 10),
                arrive(
                  0.72,
                  0.86,
                  AppButton.secondary(
                    label: AppStrings.logIn,
                    onPressed: () => context.push(AppRoutes.login),
                  ),
                  lift: 12,
                ),
                const SizedBox(height: 18),
                arrive(
                  0.82,
                  0.96,
                  Text(
                    AppStrings.brandPromise,
                    textAlign: TextAlign.center,
                    style: type.caption.copyWith(color: palette.textSubtle),
                  ),
                  lift: 0,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The loading line that becomes the Get Started button: a short track filling with
/// terracotta, then widening and thickening into the button, which takes over once grown.
class _GetStarted extends StatelessWidget {
  const _GetStarted({required this.fill, required this.grow});

  final double fill;
  final double grow;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    if (grow >= 1) {
      return AppButton.primary(
        label: AppStrings.getStarted,
        onPressed: () => context.push(AppRoutes.register),
      );
    }
    return SizedBox(
      height: AppSizes.buttonHeight,
      child: LayoutBuilder(
        builder: (context, box) => Center(
          child: Container(
            width: lerpDouble(72, box.maxWidth, grow),
            height: lerpDouble(4, AppSizes.buttonHeight, grow),
            clipBehavior: Clip.antiAlias,
            decoration: BoxDecoration(
              color: Color.lerp(palette.burnt.withValues(alpha: 0.28), palette.accent, grow),
              borderRadius: BorderRadius.circular(lerpDouble(2, AppRadii.button, grow)!),
            ),
            child: Stack(
              alignment: Alignment.center,
              children: [
                Align(
                  alignment: Alignment.centerLeft,
                  child: FractionallySizedBox(
                    widthFactor: fill,
                    heightFactor: 1,
                    child: ColoredBox(color: palette.accent),
                  ),
                ),
                if (grow > 0.6)
                  Opacity(
                    opacity: (grow - 0.6) / 0.4,
                    child: Text(
                      AppStrings.getStarted,
                      maxLines: 1,
                      overflow: TextOverflow.clip,
                      style: context.type.label.copyWith(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: palette.onAccent,
                      ),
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
