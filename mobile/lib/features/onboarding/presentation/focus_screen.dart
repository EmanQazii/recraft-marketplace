import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/layout/entry_layout.dart';
import '../../../core/widgets/selection/choice_card.dart';
import '../../../core/widgets/selection/selection_mark.dart';
import '../../auth/presentation/widgets/screen_intro.dart';
import '../application/onboarding_controller.dart';
import '../domain/interest.dart';
import '../onboarding_strings.dart';
import 'widgets/interest_art.dart';

/// Figma "Onboarding 5 · Choose your primary intention": one choice among the interests
/// picked on the previous screen (radio cards), then Finish Setup saves everything.
///
/// Added to the frame: when a chosen interest needs a provider application (selling,
/// offering services) a note says so, because interests never grant those capabilities.
class FocusScreen extends ConsumerStatefulWidget {
  const FocusScreen({super.key});

  @override
  ConsumerState<FocusScreen> createState() => _FocusScreenState();
}

class _FocusScreenState extends ConsumerState<FocusScreen> {
  bool _saving = false;

  Future<void> _finish() async {
    setState(() => _saving = true);
    await ref.read(onboardingProvider.notifier).finish();
    if (mounted) context.go(AppRoutes.home);
  }

  void _back() => context.canPop() ? context.pop() : context.go(AppRoutes.onboardingInterests);

  @override
  Widget build(BuildContext context) {
    final draft = ref.watch(onboardingProvider);
    final controller = ref.read(onboardingProvider.notifier);
    final palette = context.palette;
    final type = context.type;
    final choices = draft.ordered;
    final needsApplication = draft.interests.any((i) => i.needsProviderApplication);

    return EntryLayout(
      bodyTop: 26,
      body: Column(
        children: [
          const ScreenIntro(
            title: OnboardingStrings.focusTitle,
            body: OnboardingStrings.focusBody,
            compact: true,
            gap: 10,
          ),
          const SizedBox(height: AppSpacing.lg),
          if (choices.isEmpty)
            const _EmptyChoices()
          else
            for (final (i, interest) in choices.indexed) ...[
              if (i > 0) const SizedBox(height: AppSpacing.xs),
              Entrance(
                delay: AppMotion.staggered(3 + i),
                child: ChoiceCard(
                  title: interest.title,
                  description: interest.description,
                  art: InterestArt(interest),
                  shape: SelectionShape.circle,
                  selected: draft.focus == interest,
                  onTap: () => controller.chooseFocus(interest),
                ),
              ),
            ],
          Reveal(
            visible: needsApplication,
            child: Padding(
              padding: const EdgeInsets.only(top: AppSpacing.md),
              child: Container(
                padding: const EdgeInsets.all(AppSpacing.sm),
                decoration: BoxDecoration(
                  color: palette.highlight,
                  borderRadius: BorderRadius.circular(AppRadii.field),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.verified_user_outlined, size: 20, color: palette.warm),
                    const SizedBox(width: AppSpacing.xs),
                    Expanded(
                      child: Text(
                        OnboardingStrings.providerNote,
                        style: type.micro.copyWith(color: palette.textStrong),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
      footer: Column(
        children: [
          Text(
            OnboardingStrings.focusNote,
            textAlign: TextAlign.center,
            style: type.note.copyWith(color: palette.primary),
          ),
          const SizedBox(height: 14),
          AppButton.primary(
            label: OnboardingStrings.finishSetup,
            loading: _saving,
            onPressed: draft.canFinish ? _finish : null,
          ),
          const SizedBox(height: AppSpacing.sm),
          AppButton.secondary(label: AppStrings.back, onPressed: _back),
        ],
      ),
    );
  }
}

/// Shown if the screen is opened without any interest chosen.
class _EmptyChoices extends StatelessWidget {
  const _EmptyChoices();

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Entrance(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: AppSpacing.xl),
        child: Column(
          children: [
            const IdleMotion(
              child: SizedBox.square(dimension: 56, child: InterestArt(Interest.findMaterials)),
            ),
            const SizedBox(height: AppSpacing.md),
            Text(
              OnboardingStrings.focusEmptyTitle,
              textAlign: TextAlign.center,
              style: context.type.bodySmall.copyWith(color: palette.primary),
            ),
            const SizedBox(height: 10),
            Text(
              OnboardingStrings.focusEmptyBody,
              textAlign: TextAlign.center,
              style: context.type.note.copyWith(color: palette.primary),
            ),
          ],
        ),
      ),
    );
  }
}
