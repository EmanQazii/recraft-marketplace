import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/pill_link.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/skeleton.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../account_strings.dart';
import '../../domain/capabilities.dart';

/// Badge tone for a profile status.
StatusTone toneOf(ProfileStatus status) => switch (status) {
  ProfileStatus.approved => StatusTone.positive,
  ProfileStatus.pending => StatusTone.waiting,
  ProfileStatus.rejected || ProfileStatus.suspended => StatusTone.attention,
  ProfileStatus.none || ProfileStatus.draft => StatusTone.neutral,
};

/// What the workspace card offers for each status.
enum WorkspaceAction { open, apply, continueApplication, viewStatus, updateApplication }

WorkspaceAction actionFor(ProfileStatus status) => switch (status) {
  ProfileStatus.approved || ProfileStatus.suspended => WorkspaceAction.open,
  ProfileStatus.none => WorkspaceAction.apply,
  ProfileStatus.draft => WorkspaceAction.continueApplication,
  ProfileStatus.pending => WorkspaceAction.viewStatus,
  ProfileStatus.rejected => WorkspaceAction.updateApplication,
};

/// Figma "Access · seller/approved" and "Access · craft/approved", extended to every
/// status the backend reports: not applied, draft, under review, not approved, suspended.
/// The locked [reason] comes from the backend so wording stays in one place.
class WorkspaceCard extends StatelessWidget {
  const WorkspaceCard({
    super.key,
    required this.kind,
    required this.access,
    required this.onAction,
    this.reason,
  });

  final ProfileKind kind;
  final ProfileAccess access;
  final String? reason;
  final ValueChanged<WorkspaceAction> onAction;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final status = access.status;
    final action = actionFor(status);
    final label = switch (action) {
      WorkspaceAction.open => AccountStrings.open(kind),
      WorkspaceAction.apply => AccountStrings.become(kind),
      WorkspaceAction.continueApplication => AccountStrings.continueApplication,
      WorkspaceAction.viewStatus => AccountStrings.applicationStatus,
      WorkspaceAction.updateApplication => AccountStrings.updateApplication,
    };
    final body = status == ProfileStatus.none
        ? AccountStrings.invite(kind)
        : AccountStrings.workspaceBody(kind);
    final note = status == ProfileStatus.approved || status == ProfileStatus.none ? null : reason;

    return SurfaceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              _IconTile(kind: kind),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      spacing: AppSpacing.xs,
                      runSpacing: AppSpacing.xxs,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text(
                          AccountStrings.workspace(kind),
                          style: type.headline.copyWith(color: palette.textStrong),
                        ),
                        if (status != ProfileStatus.none && status != ProfileStatus.approved)
                          StatusBadge(label: AccountStrings.status(status), tone: toneOf(status)),
                      ],
                    ),
                    const SizedBox(height: 5),
                    Text(body, style: type.bodySmall.copyWith(color: palette.textSubtle)),
                  ],
                ),
              ),
            ],
          ),
          if (note != null) ...[
            const SizedBox(height: AppSpacing.sm),
            Text(note, style: type.note.copyWith(color: palette.textStrong)),
          ],
          const SizedBox(height: AppSpacing.sm),
          PillLink(label: label, large: true, filled: false, onPressed: () => onAction(action)),
        ],
      ),
    );
  }
}

class _IconTile extends StatelessWidget {
  const _IconTile({required this.kind});

  final ProfileKind kind;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Container(
      width: 44,
      height: 44,
      alignment: Alignment.center,
      decoration: BoxDecoration(color: palette.background, borderRadius: BorderRadius.circular(13)),
      child: AppIcon(
        kind == ProfileKind.seller ? AppAssets.iconStore : AppAssets.iconTool,
        size: 22,
        color: palette.textStrong,
      ),
    );
  }
}

/// Stand-in with the card's shape while capabilities load.
class WorkspaceCardSkeleton extends StatelessWidget {
  const WorkspaceCardSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    return const SurfaceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Skeleton(width: 44, height: 44, radius: 13),
              SizedBox(width: AppSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Skeleton(width: 180, height: 22),
                    SizedBox(height: AppSpacing.xs),
                    Skeleton(height: 14),
                  ],
                ),
              ),
            ],
          ),
          SizedBox(height: AppSpacing.md),
          Skeleton(height: 41, radius: 21),
        ],
      ),
    );
  }
}
