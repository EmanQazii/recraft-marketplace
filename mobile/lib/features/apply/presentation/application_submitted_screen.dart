import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/result_badge.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../apply_strings.dart';

/// Figma "ReCraft · Application submitted" (199:2850).
class ApplicationSubmittedScreen extends StatelessWidget {
  const ApplicationSubmittedScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final parts = <Widget>[
      const Center(child: ResultBadge(success: true)),
      const SizedBox(height: AppSpacing.lg),
      Text(
        ApplyStrings.submittedTitle,
        textAlign: TextAlign.center,
        style: type.title.copyWith(fontSize: 28, color: palette.textStrong),
      ),
      const SizedBox(height: 6),
      Text(
        ApplyStrings.submittedBody,
        textAlign: TextAlign.center,
        style: type.bodySmall.copyWith(color: palette.textSubtle),
      ),
    ];
    return Scaffold(
      appBar: const AppHeaderBar(title: ApplyStrings.title),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          72,
          AppSpacing.pageGutter,
          AppSpacing.lg,
        ),
        children: [
          for (final (i, p) in parts.indexed)
            Entrance(delay: AppMotion.staggered(1 + i ~/ 2), child: p),
        ],
      ),
      bottomNavigationBar: BottomActionArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AppButton.primary(
              label: ApplyStrings.viewStatus,
              onPressed: () => context.pushReplacement(AppRoutes.applications),
            ),
            const SizedBox(height: 10),
            AppButton.secondary(label: ApplyStrings.backToStudio, onPressed: () => context.pop()),
          ],
        ),
      ),
    );
  }
}
