import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/status_badge.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/account_strings.dart';
import '../../account/domain/capabilities.dart';
import '../../account/presentation/widgets/workspace_card.dart' show toneOf;
import '../application/application_providers.dart';
import '../apply_strings.dart';
import '../domain/provider_profile.dart';
import 'widgets/step_intro.dart';

/// Figma "ReCraft · Application status" (199:2854): a card per role applied for, with the
/// review state, the reviewer's reason when not approved, what is still missing for a
/// draft, and the next action. Pull down to refresh.
class ApplicationStatusScreen extends ConsumerWidget {
  const ApplicationStatusScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final seed = ref.watch(applicationSeedProvider);
    final Widget body = switch (seed) {
      AsyncData(:final value) => _Applications(seed: value),
      AsyncError(:final error) when !seed.isLoading => EmptyState(
        icon: Icons.cloud_off_outlined,
        title: ApplyStrings.loadFailed,
        message: error is ApiException ? error.message : '',
        action: AppButton.secondary(
          label: ApplyStrings.retry,
          expand: false,
          onPressed: () => ref.invalidate(applicationSeedProvider),
        ),
      ),
      _ => const Center(child: CircularProgressIndicator()),
    };
    return Scaffold(
      appBar: const AppHeaderBar(title: ApplyStrings.statusTitle),
      body: RefreshIndicator(
        color: context.palette.primary,
        backgroundColor: context.palette.field,
        onRefresh: () async => ref.refreshApplications(),
        child: body,
      ),
    );
  }
}

class _Applications extends StatelessWidget {
  const _Applications({required this.seed});

  final ApplicationSeed seed;

  @override
  Widget build(BuildContext context) {
    final kinds = [
      for (final k in ProfileKind.values)
        if (seed.capabilities.of(k).status != ProfileStatus.none) k,
    ];
    final children = <Widget>[
      const StepIntro(
        title: ApplyStrings.yourApplications,
        body: ApplyStrings.yourApplicationsBody,
      ),
      if (kinds.isEmpty)
        EmptyState(
          icon: Icons.assignment_outlined,
          title: ApplyStrings.noApplications,
          message: ApplyStrings.noApplicationsBody,
          action: AppButton.primary(
            label: ApplyStrings.apply,
            expand: false,
            onPressed: () => context.pushReplacement(AppRoutes.apply),
          ),
        ),
      for (final k in kinds)
        _ApplicationCard(
          kind: k,
          status: seed.capabilities.of(k).status,
          profile: seed.profiles[k],
        ),
    ];
    return ListView.separated(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        AppSpacing.lg,
        AppSpacing.pageGutter,
        AppSpacing.lg,
      ),
      itemCount: children.length,
      separatorBuilder: (_, _) => const SizedBox(height: 18),
      itemBuilder: (context, i) => Entrance(delay: AppMotion.staggered(i), child: children[i]),
    );
  }
}

class _ApplicationCard extends StatelessWidget {
  const _ApplicationCard({required this.kind, required this.status, this.profile});

  final ProfileKind kind;
  final ProfileStatus status;
  final ProviderProfile? profile;

  static IconData _icon(ProfileStatus status) => switch (status) {
    ProfileStatus.approved => Icons.check_circle_outline,
    ProfileStatus.rejected => Icons.cancel_outlined,
    ProfileStatus.pending => Icons.schedule,
    ProfileStatus.suspended => Icons.pause_circle_outline,
    ProfileStatus.draft || ProfileStatus.none => Icons.edit_outlined,
  };

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final p = profile;
    final submitted = p?.submittedAt;
    final reason = status == ProfileStatus.suspended ? p?.suspendedReason : p?.rejectionReason;

    final (String? message, String? action, VoidCallback? onAction) = switch (status) {
      ProfileStatus.approved || ProfileStatus.suspended => (
        status == ProfileStatus.approved ? ApplyStrings.approvedBody : ApplyStrings.suspendedBody,
        ApplyStrings.openWorkspace,
        () => context.push(kind == ProfileKind.seller ? AppRoutes.seller : AppRoutes.workshop),
      ),
      ProfileStatus.pending => (ApplyStrings.pendingBody, null, null),
      ProfileStatus.rejected => (
        null,
        ApplyStrings.resubmit,
        () => context.push(AppRoutes.applyFor(kind)),
      ),
      ProfileStatus.draft || ProfileStatus.none => (
        ApplyStrings.draftBody,
        ApplyStrings.continueApplication,
        () => context.push(AppRoutes.applyFor(kind)),
      ),
    };

    return SurfaceCard(
      padding: const EdgeInsets.all(15),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              AppIcon(
                kind == ProfileKind.seller ? AppAssets.iconStore : AppAssets.iconTool,
                color: palette.textStrong,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  ApplyStrings.roleName(kind),
                  style: type.headline.copyWith(fontSize: 21, color: palette.textStrong),
                ),
              ),
              StatusBadge(
                label: AccountStrings.status(status),
                tone: toneOf(status),
                icon: _icon(status),
              ),
            ],
          ),
          if (submitted != null && status == ProfileStatus.pending) ...[
            const SizedBox(height: 9),
            Text(
              ApplyStrings.submittedOn(Formats.date(submitted)),
              style: type.note.copyWith(color: palette.textSubtle),
            ),
          ],
          if (message != null) ...[
            const SizedBox(height: 9),
            Text(message, style: type.bodySmall.copyWith(color: palette.textStrong)),
          ],
          if (reason != null && reason.trim().isNotEmpty) ...[
            const SizedBox(height: 9),
            Text(
              ApplyStrings.reviewReason,
              style: type.note.copyWith(fontWeight: FontWeight.w500, color: palette.textStrong),
            ),
            const SizedBox(height: 4),
            Text(reason, style: type.bodySmall.copyWith(color: palette.textSubtle)),
          ],
          if (p != null && p.canSubmit && p.missing.isNotEmpty) ...[
            const SizedBox(height: 9),
            for (final m in p.missing)
              Padding(
                padding: const EdgeInsets.only(top: 3),
                child: Row(
                  children: [
                    Icon(Icons.info_outline, size: 16, color: palette.warm),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        ApplyStrings.missing(m),
                        style: type.note.copyWith(color: palette.textStrong),
                      ),
                    ),
                  ],
                ),
              ),
          ],
          if (action != null) ...[
            const SizedBox(height: 12),
            _PillButton(label: action, onPressed: onAction!),
          ],
        ],
      ),
    );
  }
}

/// Figma "Open seller workspace" / "Resubmit craft": a 44 px ivory pill.
class _PillButton extends StatelessWidget {
  const _PillButton({required this.label, required this.onPressed});

  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return PressScale(
      child: OutlinedButton(
        onPressed: onPressed,
        style: OutlinedButton.styleFrom(
          foregroundColor: palette.primary,
          backgroundColor: palette.background,
          minimumSize: const Size(0, 44),
          padding: const EdgeInsets.symmetric(horizontal: 12),
          side: BorderSide(color: palette.line),
          shape: const StadiumBorder(),
          textStyle: context.type.note.copyWith(fontSize: 13, fontWeight: FontWeight.w500),
        ),
        child: Text(label),
      ),
    );
  }
}
