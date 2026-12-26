import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/feedback/status_badge.dart';
import '../../../../core/widgets/media/image_thumb.dart';
import '../../../plan/domain/quote_request.dart';
import '../../domain/job.dart';
import '../../domain/open_job.dart';
import '../../domain/workshop_request.dart';
import '../../workshop_strings.dart';

/// The small outlined pill used for "View Request" and "View Job".
class CardAction extends StatelessWidget {
  const CardAction({super.key, required this.label, required this.onPressed});

  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return OutlinedButton(
      onPressed: onPressed,
      style: OutlinedButton.styleFrom(
        foregroundColor: palette.primary,
        backgroundColor: palette.background,
        minimumSize: const Size(0, 36),
        padding: const EdgeInsets.symmetric(horizontal: 13),
        side: BorderSide(color: palette.line),
        shape: const StadiumBorder(),
        textStyle: context.type.label.copyWith(fontWeight: FontWeight.w700),
      ),
      child: Text(label),
    );
  }
}

/// Figma request card on "Project Requests": photo, title, buyer, sizes, material
/// availability, when it came in and "View Request".
class WorkshopRequestCard extends StatelessWidget {
  const WorkshopRequestCard({
    super.key,
    required this.request,
    required this.onTap,
    this.compact = false,
  });

  final QuoteRequest request;
  final VoidCallback onTap;

  /// The workspace version: no availability box, no badge.
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final r = request;
    final availability = r.availability;
    return PressScale(
      pressedScale: 0.98,
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ImageThumb(
                    url: r.photos.firstOrNull?.thumbUrl,
                    size: compact ? 72 : 86,
                    icon: Icons.chair_outlined,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          r.title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          WorkshopStrings.buyer(r.customerName),
                          style: type.note.copyWith(color: palette.textSubtle),
                        ),
                        if (compact)
                          Text(
                            WorkshopStrings.received(r.createdAt),
                            style: type.note.copyWith(
                              fontWeight: FontWeight.w600,
                              color: palette.primary,
                            ),
                          )
                        else if (r.sizesLine != null)
                          Text(
                            r.sizesLine!,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.note.copyWith(
                              fontWeight: FontWeight.w600,
                              color: palette.textStrong,
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
              if (!compact && availability != null) ...[
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: palette.background,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        WorkshopStrings.availability,
                        style: type.micro.copyWith(
                          fontWeight: FontWeight.w700,
                          color: palette.primary,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(availability, style: type.note.copyWith(color: palette.textStrong)),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: compact
                        ? const SizedBox.shrink()
                        : Text(
                            WorkshopStrings.received(r.createdAt),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.micro.copyWith(color: palette.textSubtle),
                          ),
                  ),
                  if (!compact) ...[
                    StatusBadge(
                      label: r.invitationLabel,
                      tone: r.invitationLabel == 'New' ? StatusTone.waiting : StatusTone.neutral,
                    ),
                    const SizedBox(width: 8),
                  ],
                  CardAction(label: WorkshopStrings.viewRequest, onPressed: onTap),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Figma job card on "Active Jobs": title, buyer, agreed total, status and "View Job".
class JobCard extends StatelessWidget {
  const JobCard({super.key, required this.job, required this.onTap, this.showTotal = true});

  final Job job;
  final VoidCallback onTap;
  final bool showTotal;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final j = job;
    return PressScale(
      pressedScale: 0.98,
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const ImageThumb(url: null, size: 72, icon: Icons.handyman_outlined),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          j.title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          WorkshopStrings.buyer(j.customerName),
                          style: type.note.copyWith(color: palette.textSubtle),
                        ),
                        if (showTotal)
                          Text(
                            Formats.money(j.agreedTotal),
                            style: type.headline.copyWith(fontSize: 18, color: palette.primary),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              SizedBox(
                width: double.infinity,
                child: Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  runSpacing: 6,
                  children: [
                    StatusBadge(label: j.status.label, tone: j.status.tone, icon: j.status.icon),
                    CardAction(label: WorkshopStrings.viewJob, onPressed: onTap),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// A public job on the job board: photo, title, distance, budget, when it was posted and
/// how many craftsmen have quoted.
class OpenJobCard extends StatelessWidget {
  const OpenJobCard({super.key, required this.job, required this.onTap});

  final OpenJob job;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final meta = [
      WorkshopStrings.kmAway(job.distanceKm),
      if (job.budget != null) Formats.money(job.budget!),
    ].join(' · ');
    return PressScale(
      pressedScale: 0.98,
      child: GestureDetector(
        onTap: onTap,
        child: SurfaceCard(
          radius: 16,
          padding: const EdgeInsets.all(12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ImageThumb(url: job.imageUrl, size: 86, icon: Icons.chair_outlined),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (job.matchesServices) ...[
                      const StatusBadge(
                        label: WorkshopStrings.matchesServices,
                        tone: StatusTone.positive,
                        icon: Icons.verified_outlined,
                      ),
                      const SizedBox(height: 6),
                    ],
                    Text(
                      job.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: type.cardTitle.copyWith(fontSize: 17, color: palette.textStrong),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      meta,
                      style: type.note.copyWith(
                        fontWeight: FontWeight.w600,
                        color: palette.primary,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${WorkshopStrings.posted(job.createdAt)} · '
                      '${WorkshopStrings.quotesSoFar(job.quoteCount)}',
                      style: type.micro.copyWith(color: palette.textSubtle),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
