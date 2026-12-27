import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/buttons/pill_link.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/app_sheet.dart';
import '../../../core/widgets/feedback/coming_soon.dart';
import '../../../core/widgets/feedback/confirm_sheet.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/lists/settings_group.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../apply/apply_strings.dart';
import '../../auth/application/session_controller.dart';
import '../../auth/data/auth_user.dart';
import '../../purchasing/application/delivery_location.dart';
import '../../purchasing/presentation/widgets/location_sheet.dart';
import '../../purchasing/purchasing_strings.dart';
import '../account_strings.dart';
import '../application/capabilities_provider.dart';
import '../domain/capabilities.dart';
import 'widgets/workspace_card.dart';

/// Figma "ReCraft · Profile & Settings" (node 195:2653), adjusted to what the backend
/// supports today:
/// * "Edit Profile" opens the account details read-only: there is no endpoint to change
///   name, email or phone;
/// * "My Addresses" becomes "My Location", the one place the backend keeps for a buyer, and
///   approved sellers and craftsmen change their pickup or workshop point here;
/// * "Privacy & Security" is left out (no backend support); "Buying Preferences" maps to
///   `/me/preferences` and arrives with Explore;
/// * workspace rows show their application status from `/me/capabilities`.
class ProfileSettingsScreen extends ConsumerWidget {
  const ProfileSettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).value;
    final caps = ref.watch(capabilitiesProvider).value;
    const soon = StatusBadge(label: AccountStrings.soon);

    final location = ref.watch(deliveryLocationProvider);

    void comingSoon(String feature) => showComingSoon(context, feature);
    void info(String title, String body) =>
        showMessageSheet(context, title: title, message: body, actionLabel: AppStrings.gotIt);

    SettingsRow workspaceRow(ProfileKind kind) {
      final status = caps?.of(kind).status;
      return SettingsRow(
        label: AccountStrings.workspace(kind),
        trailing: status == null
            ? null
            : StatusBadge(label: AccountStrings.status(status), tone: toneOf(status)),
        onTap: () {
          final access = caps?.of(kind);
          if (access != null && access.canOpenWorkspace) {
            context.push(kind == ProfileKind.seller ? AppRoutes.seller : AppRoutes.workshop);
          } else if (status == null || status == ProfileStatus.none) {
            context.push(AppRoutes.applyFor(kind));
          } else {
            context.push(AppRoutes.applications);
          }
        },
      );
    }

    final sections = <Widget>[
      if (user != null) _ProfileHeader(user: user),
      SettingsGroup(
        title: AccountStrings.myAccount,
        rows: [
          SettingsRow(
            label: PurchasingStrings.myLocation,
            trailing: location.isLoading
                ? null
                : _RowValue(location.value?.label ?? AccountStrings.notSet),
            onTap: () => showLocationSheet(context),
          ),
          SettingsRow(label: AccountStrings.savedItems, onTap: () => context.push(AppRoutes.saved)),
          SettingsRow(
            label: AccountStrings.buyingPreferences,
            trailing: soon,
            onTap: () => comingSoon(AccountStrings.buyingPreferences),
          ),
        ],
      ),
      if (caps == null || !caps.isAdmin)
        SettingsGroup(
          title: AccountStrings.myWorkspaces,
          rows: [
            workspaceRow(ProfileKind.seller),
            workspaceRow(ProfileKind.craftsman),
            for (final kind in ProfileKind.values)
              if (caps?.of(kind).status == ProfileStatus.approved)
                SettingsRow(
                  label: ApplyStrings.point(kind),
                  onTap: () => context.push(AppRoutes.providerLocation(kind)),
                ),
            if (caps?.hasApplication ?? false)
              SettingsRow(
                label: AccountStrings.applicationStatus,
                onTap: () => context.push(AppRoutes.applications),
              ),
          ],
        ),
      SettingsGroup(
        title: AccountStrings.preferences,
        rows: [
          SettingsRow(
            label: AccountStrings.notifications,
            trailing: soon,
            onTap: () => comingSoon(AccountStrings.notifications),
          ),
          SettingsRow(
            label: AccountStrings.helpAndSupport,
            onTap: () => info(AccountStrings.helpAndSupport, AccountStrings.helpBody),
          ),
        ],
      ),
      SettingsGroup(
        title: AccountStrings.about,
        rows: [
          SettingsRow(
            label: AccountStrings.aboutReCraft,
            trailing: Text(
              'v${AppStrings.appVersion}',
              style: context.type.micro.copyWith(color: context.palette.textSubtle),
            ),
            onTap: () => info(AccountStrings.aboutReCraft, AccountStrings.aboutBody),
          ),
          SettingsRow(
            label: AccountStrings.terms,
            onTap: () => info(AccountStrings.terms, AccountStrings.policyBody),
          ),
          SettingsRow(
            label: AccountStrings.privacy,
            onTap: () => info(AccountStrings.privacy, AccountStrings.policyBody),
          ),
        ],
      ),
      const _LogOutButton(),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: AccountStrings.profileAndSettings),
      body: ListView.separated(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          AppSpacing.md,
          AppSpacing.pageGutter,
          AppSpacing.lg,
        ),
        itemCount: sections.length,
        separatorBuilder: (_, _) => const SizedBox(height: 17),
        itemBuilder: (context, i) => Entrance(delay: AppMotion.staggered(i), child: sections[i]),
      ),
    );
  }
}

/// The current value of a setting, beside its row's chevron.
class _RowValue extends StatelessWidget {
  const _RowValue(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(maxWidth: 170),
    child: Text(
      text,
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      style: context.type.bodySmall.copyWith(color: context.palette.textSubtle),
    ),
  );
}

class _ProfileHeader extends StatelessWidget {
  const _ProfileHeader({required this.user});

  final AuthUser user;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SurfaceCard(
      child: Column(
        children: [
          Row(
            children: [
              Hero(
                tag: 'account-avatar',
                child: InitialsAvatar(name: user.fullName, size: 63),
              ),
              const SizedBox(width: 13),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(user.fullName, style: type.tabTitle.copyWith(color: palette.textStrong)),
                    const SizedBox(height: AppSpacing.xxs),
                    Text(user.email, style: type.bodySmall.copyWith(color: palette.textSubtle)),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 13),
          PillLink(
            label: AccountStrings.personalInformation,
            onPressed: () => _showDetails(context),
          ),
        ],
      ),
    );
  }

  void _showDetails(BuildContext context) => showModalBottomSheet<void>(
    context: context,
    useRootNavigator: true,
    builder: (context) {
      final palette = context.palette;
      final type = context.type;
      Widget line(String label, String value) => Padding(
        padding: const EdgeInsets.only(bottom: AppSpacing.sm),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
              width: 72,
              child: Text(label, style: type.label.copyWith(color: palette.primary)),
            ),
            Expanded(
              child: SelectableText(value, style: type.body.copyWith(color: palette.textStrong)),
            ),
          ],
        ),
      );
      return SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.lg, 0, AppSpacing.lg, AppSpacing.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                AccountStrings.personalInformation,
                style: type.tabTitle.copyWith(color: palette.textStrong),
              ),
              const SizedBox(height: AppSpacing.md),
              line(AccountStrings.name, user.fullName),
              line(AccountStrings.email, user.email),
              line(AccountStrings.phone, user.phone),
              const SizedBox(height: AppSpacing.xs),
              Text(
                AccountStrings.detailsNote,
                style: type.note.copyWith(color: palette.textSubtle),
              ),
            ],
          ),
        ),
      );
    },
  );
}

class _LogOutButton extends ConsumerWidget {
  const _LogOutButton();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final palette = context.palette;
    final radius = BorderRadius.circular(21);
    return Material(
      color: palette.tonal,
      shape: RoundedRectangleBorder(borderRadius: radius),
      child: InkWell(
        borderRadius: radius,
        onTap: () async {
          final confirmed = await showConfirmSheet(
            context,
            title: AccountStrings.logOutTitle,
            message: AccountStrings.logOutBody,
            confirmLabel: AccountStrings.logOut,
            cancelLabel: AccountStrings.stayLoggedIn,
          );
          if (!confirmed) return;
          await ref.read(sessionProvider.notifier).signOut();
          if (context.mounted) context.go(AppRoutes.welcome);
        },
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: AppSizes.tapTarget),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
            child: Align(
              alignment: Alignment.centerLeft,
              child: Text(
                AccountStrings.logOut,
                style: context.type.label.copyWith(
                  color: palette.accent,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
