import 'package:flutter/material.dart';

import '../../theme/tokens/app_dimens.dart';
import 'brand_header.dart';

/// Page frame shared by the auth and onboarding screens: the [header] pinned at the top,
/// then a centred column (max 440 wide, 36 px gutters) with [body] at the top and [footer]
/// at the bottom. Spare height goes between them; when the keyboard or a small phone leaves
/// too little, everything scrolls instead of overflowing.
class EntryLayout extends StatelessWidget {
  const EntryLayout({
    super.key,
    required this.body,
    this.footer,
    this.header = const BrandHeader(),
    this.bodyTop = AppSpacing.lg,
  });

  final Widget header;
  final Widget body;
  final Widget? footer;

  /// Gap between the header and [body].
  final double bodyTop;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            const SizedBox(height: AppSpacing.xxs),
            header,
            Expanded(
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
                          AppSpacing.md,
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
          ],
        ),
      ),
    );
  }
}
