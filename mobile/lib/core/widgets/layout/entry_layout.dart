import 'package:flutter/material.dart';

import '../../motion/motion.dart';
import '../../theme/tokens/app_dimens.dart';
import '../surfaces/wood.dart';
import 'brand_header.dart';

/// Page frame shared by the auth and onboarding screens: light-oak wood with the [header]
/// on top (and, with [hangingTag], the ReCraft tag hanging from the top edge), then the cream
/// sheet holding [body] at the top and [footer] at the bottom. Spare height goes between
/// them; when the keyboard or a small phone leaves too little, the sheet scrolls instead of
/// overflowing. While the keyboard is up the tag folds away to give the form the room.
class EntryLayout extends StatelessWidget {
  const EntryLayout({
    super.key,
    required this.body,
    this.footer,
    this.header = const BrandHeader(),
    this.bodyTop = AppSpacing.lg,
    this.hangingTag = false,
  });

  final Widget header;
  final Widget body;
  final Widget? footer;

  /// Gap between the top of the sheet and [body].
  final double bodyTop;

  /// Hang the brand tag over the sheet (log in, sign up).
  final bool hangingTag;

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    final top = media.padding.top;
    final short = media.size.height < 640;
    final typing = media.viewInsets.bottom > 0;
    final twine = short ? 6.0 : 20.0;
    // The tag is about 95 px below its twine; leave a little wood under it.
    final tagZone = top + twine + 95 + (short ? 12 : 24);
    final headerZone = top + AppSpacing.xxs + AppSizes.headerHeight + AppSpacing.sm;
    final zone = hangingTag && !typing ? tagZone : headerZone;

    return Scaffold(
      body: WoodSurface(
        child: Column(
          children: [
            AnimatedContainer(
              duration: AppMotion.medium,
              curve: AppMotion.emphasized,
              height: zone,
              child: ClipRect(
                child: Stack(
                  clipBehavior: Clip.none,
                  children: [
                    if (hangingTag)
                      Positioned(
                        top: 0,
                        left: 0,
                        right: 0,
                        child: Center(
                          child: AnimatedOpacity(
                            duration: AppMotion.fast,
                            opacity: typing ? 0 : 1,
                            child: Entrance(
                              offset: const Offset(0, -24),
                              child: BrandTag(width: 160, twine: top + twine, promise: !short),
                            ),
                          ),
                        ),
                      ),
                    Positioned(top: top + AppSpacing.xxs, left: 0, right: 0, child: header),
                  ],
                ),
              ),
            ),
            Expanded(
              child: WoodSheet(
                child: LayoutBuilder(
                  builder: (context, viewport) => SingleChildScrollView(
                    keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
                    child: Center(
                      child: ConstrainedBox(
                        constraints: BoxConstraints(
                          minHeight: viewport.maxHeight,
                          maxWidth: AppSizes.maxContentWidth,
                        ),
                        child: Padding(
                          padding: EdgeInsets.fromLTRB(
                            AppSpacing.screenGutter,
                            bodyTop,
                            AppSpacing.screenGutter,
                            AppSpacing.md + media.padding.bottom,
                          ),
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              body,
                              if (footer != null)
                                Padding(
                                  padding: const EdgeInsets.only(top: AppSpacing.lg),
                                  child: footer,
                                ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
