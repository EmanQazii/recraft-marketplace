import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/brand/brand_lockup.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../auth/application/session_controller.dart';
import '../../onboarding/data/onboarding_store.dart';

/// Where signed-in users land until the home shell (Explore, Plan, Activity, Chat, Studio)
/// is built. Shows who is signed in and their onboarding focus, and can sign out.
class HomePlaceholderScreen extends ConsumerWidget {
  const HomePlaceholderScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).value;
    final answers = user == null ? null : ref.read(onboardingStoreProvider).read(user.id);
    final palette = context.palette;
    final type = context.type;

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.screenGutter),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Entrance.pop(child: BrandLockup()),
                const SizedBox(height: AppSpacing.xl),
                Entrance(
                  delay: AppMotion.staggered(1),
                  child: Text(
                    'Hi ${user?.firstName ?? ''}!',
                    textAlign: TextAlign.center,
                    style: type.title.copyWith(color: palette.textStrong),
                  ),
                ),
                const SizedBox(height: AppSpacing.xs),
                Entrance(
                  delay: AppMotion.staggered(2),
                  child: Text(
                    answers == null
                        ? 'Your home screen is being built next.'
                        : 'Your home screen is being built next. It will start with '
                              '"${answers.focus.title}".',
                    textAlign: TextAlign.center,
                    style: type.body.copyWith(color: palette.textMuted),
                  ),
                ),
                const SizedBox(height: AppSpacing.xl),
                Entrance(
                  delay: AppMotion.staggered(3),
                  child: AppButton.secondary(
                    label: 'Sign out',
                    onPressed: () async {
                      await ref.read(sessionProvider.notifier).signOut();
                      if (context.mounted) context.go(AppRoutes.welcome);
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
