import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/buttons/pill_link.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/coming_soon.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../auth/application/session_controller.dart';
import '../../shell/presentation/widgets/notifications_button.dart';
import '../../shell/shell_strings.dart';
import '../account_strings.dart';
import '../application/capabilities_provider.dart';
import '../domain/capabilities.dart';
import 'widgets/workspace_card.dart';

/// Figma "ReCraft · Studio Home" (node 24:145): the buyer profile, then the seller and
/// craftsman workspaces as `GET /me/capabilities` reports them. Pull down to refresh.
class StudioScreen extends ConsumerWidget {
  const StudioScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final capabilities = ref.watch(capabilitiesProvider);

    final cards = <Widget>[
      const _BuyerProfileCard(),
      ...switch (capabilities) {
        AsyncData(:final value) => _workspaces(context, value),
        AsyncError() when !capabilities.isLoading => [
          SurfaceCard(
            child: EmptyState(
              icon: Icons.cloud_off_outlined,
              title: AccountStrings.loadFailed,
              message: switch (capabilities.error) {
                ApiException(:final message) => message,
                _ => '',
              },
              action: AppButton.secondary(
                label: AccountStrings.retry,
                expand: false,
                onPressed: () => ref.invalidate(capabilitiesProvider),
              ),
            ),
          ),
        ],
        _ => const [WorkspaceCardSkeleton(), WorkspaceCardSkeleton()],
      },
    ];

    return Scaffold(
      appBar: const TabHeaderBar(title: ShellStrings.studio, actions: [NotificationsButton()]),
      body: RefreshIndicator(
        color: context.palette.primary,
        backgroundColor: context.palette.field,
        onRefresh: () => ref.refresh(capabilitiesProvider.future),
        child: ListView.separated(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.pageGutter,
            AppSpacing.md,
            AppSpacing.pageGutter,
            22,
          ),
          itemCount: cards.length,
          separatorBuilder: (_, _) => const SizedBox(height: 14),
          itemBuilder: (context, i) => Entrance(
            key: ValueKey('${cards[i].runtimeType}$i'),
            delay: AppMotion.staggered(i),
            child: cards[i],
          ),
        ),
      ),
    );
  }

  List<Widget> _workspaces(BuildContext context, Capabilities caps) {
    if (caps.isAdmin) {
      return [
        SurfaceCard(
          child: Text(
            AccountStrings.adminNote,
            style: context.type.bodySmall.copyWith(color: context.palette.textStrong),
          ),
        ),
      ];
    }
    return [
      for (final kind in ProfileKind.values)
        WorkspaceCard(
          kind: kind,
          access: caps.of(kind),
          reason:
              caps.features[kind == ProfileKind.seller ? 'list_material' : 'manage_craft']?.reason,
          onAction: (action) => _onWorkspaceAction(context, kind, action),
        ),
      // Shown on its own unless a card already offers it (an application under review).
      if (caps.hasApplication &&
          !ProfileKind.values.any(
            (k) => actionFor(caps.of(k).status) == WorkspaceAction.viewStatus,
          ))
        PillLink(
          label: AccountStrings.applicationStatus,
          onPressed: () => showComingSoon(context, AccountStrings.applicationStatus),
        ),
    ];
  }

  void _onWorkspaceAction(BuildContext context, ProfileKind kind, WorkspaceAction action) {
    if (kind == ProfileKind.seller && action == WorkspaceAction.open) {
      context.push(AppRoutes.seller);
      return;
    }
    // The Craftsman Workspace (Figma 06) and the provider application (08) are later phases.
    final feature = action == WorkspaceAction.open
        ? AccountStrings.workspace(kind)
        : 'The provider application';
    showComingSoon(context, feature);
  }
}

class _BuyerProfileCard extends ConsumerWidget {
  const _BuyerProfileCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final type = context.type;
    final user = ref.watch(sessionProvider).value;
    return SurfaceCard(
      child: Column(
        children: [
          Row(
            children: [
              Hero(
                tag: 'account-avatar',
                child: InitialsAvatar(name: user?.fullName ?? ''),
              ),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      AccountStrings.buyerProfile,
                      style: type.headline.copyWith(color: palette.textStrong),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      AccountStrings.buyerProfileBody,
                      style: type.bodySmall.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          PillLink(
            label: AccountStrings.profileAndSettings,
            onPressed: () => context.push(AppRoutes.account),
          ),
        ],
      ),
    );
  }
}
