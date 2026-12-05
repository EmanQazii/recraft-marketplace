import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/avatar/initials_avatar.dart';
import '../../../../core/widgets/brand/brand_lockup.dart';
import '../../../auth/application/session_controller.dart';
import '../../../purchasing/presentation/widgets/cart_button.dart';
import 'notifications_button.dart';

/// The top row of the Explore and Plan tabs: the brand, Selected Items, notifications and
/// the avatar that opens Profile & Settings.
class BrandHeaderRow extends ConsumerWidget {
  const BrandHeaderRow({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final name = ref.watch(sessionProvider).value?.fullName ?? '';
    return Row(
      children: [
        const Expanded(
          child: Align(
            alignment: Alignment.centerLeft,
            child: Entrance.pop(child: BrandLockup()),
          ),
        ),
        const CartButton(),
        const SizedBox(width: AppSpacing.xs),
        const NotificationsButton(),
        const SizedBox(width: AppSpacing.xs),
        Semantics(
          button: true,
          label: 'Profile & Settings',
          child: GestureDetector(
            onTap: () => context.push(AppRoutes.account),
            child: InitialsAvatar(name: name, size: 32),
          ),
        ),
      ],
    );
  }
}
