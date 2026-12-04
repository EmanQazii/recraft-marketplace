import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/layout/brand_header.dart';
import '../../../core/widgets/layout/entry_layout.dart';
import '../../../core/widgets/selection/choice_card.dart';
import '../../auth/presentation/widgets/screen_intro.dart';
import '../application/onboarding_controller.dart';
import '../domain/interest.dart';
import '../onboarding_strings.dart';
import 'widgets/interest_art.dart';

/// Figma "Onboarding 4 · Choose your interests": multi-select cards; Continue stays
/// disabled until one is chosen, and the guidance line turns into a count.
class InterestsScreen extends ConsumerWidget {
  const InterestsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final draft = ref.watch(onboardingProvider);
    final controller = ref.read(onboardingProvider.notifier);
    final palette = context.palette;

    return EntryLayout(
      header: BrandHeader(
        showBack: true,
        onBack: () => context.canPop() ? context.pop() : context.go(AppRoutes.onboarding),
      ),
      bodyTop: 26,
      body: Column(
        children: [
          const ScreenIntro(
            title: OnboardingStrings.interestsTitle,
            body: OnboardingStrings.interestsBody,
            compact: true,
            gap: 10,
          ),
          const SizedBox(height: AppSpacing.lg),
          for (final (i, interest) in Interest.values.indexed) ...[
            if (i > 0) const SizedBox(height: AppSpacing.xs),
            Entrance(
              delay: AppMotion.staggered(3 + i),
              child: ChoiceCard(
                title: interest.title,
                description: interest.description,
                art: InterestArt(interest),
                selected: draft.interests.contains(interest),
                onTap: () => controller.toggle(interest),
              ),
            ),
          ],
        ],
      ),
      footer: Column(
        children: [
          AnimatedSwitcher(
            duration: AppMotion.fast,
            child: Text(
              draft.canContinue
                  ? OnboardingStrings.selectedCount(draft.interests.length)
                  : OnboardingStrings.selectAtLeastOne,
              key: ValueKey(draft.interests.length),
              textAlign: TextAlign.center,
              style: context.type.note.copyWith(color: palette.primary),
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          AppButton.primary(
            label: AppStrings.continueLabel,
            onPressed: draft.canContinue
                ? () => context.push(AppRoutes.onboardingFocus)
                : null,
          ),
        ],
      ),
    );
  }
}
