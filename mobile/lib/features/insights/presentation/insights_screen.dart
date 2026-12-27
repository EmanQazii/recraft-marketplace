import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/surface_card.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/option_sheet.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/layout/page_section_heading.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../explore/domain/common.dart';
import '../application/insights_providers.dart';
import '../data/insights_repository.dart';
import '../domain/insights.dart';
import '../insights_strings.dart';
import 'insights_format.dart';
import 'widgets/insights_bars.dart';

/// A seller's or craftsman's own numbers for a period: earnings and the commission owed to
/// ReCraft, the other headline measures against the previous period, charts, the latest
/// completed sales, and a statement to download as PDF or CSV.
class InsightsScreen extends ConsumerStatefulWidget {
  const InsightsScreen({super.key, required this.role});

  final InsightsRole role;

  @override
  ConsumerState<InsightsScreen> createState() => _InsightsScreenState();
}

class _InsightsScreenState extends ConsumerState<InsightsScreen> {
  var _range = InsightsRange.thisMonth;
  var _downloading = false;

  (InsightsRole, InsightsRange) get _key => (widget.role, _range);

  Future<void> _download() async {
    final format = await showOptionSheet<String>(
      context,
      title: InsightsStrings.chooseFormat,
      message: InsightsStrings.chooseFormatBody,
      options: const [
        SheetOption(value: 'pdf', label: InsightsStrings.pdf, detail: InsightsStrings.pdfDetail),
        SheetOption(value: 'csv', label: InsightsStrings.csv, detail: InsightsStrings.csvDetail),
      ],
    );
    if (format == null || !mounted) return;
    setState(() => _downloading = true);
    try {
      final file = await ref
          .read(insightsRepositoryProvider)
          .statement(widget.role, _range, format);
      await ref.read(shareFileProvider)(file);
    } on Object {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..hideCurrentSnackBar()
          ..showSnackBar(const SnackBar(content: Text(InsightsStrings.downloadFailed)));
      }
    } finally {
      if (mounted) setState(() => _downloading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final insights = ref.watch(insightsProvider(_key));
    final sections = <Widget>[
      const SizedBox(height: AppSpacing.xs),
      SegmentedTabs(
        labels: InsightsStrings.ranges,
        selected: _range.index,
        onChanged: (i) => setState(() => _range = InsightsRange.values[i]),
      ),
      ...switch (insights) {
        AsyncData(:final value) => _content(context, value),
        AsyncError(:final error) => [
          const SizedBox(height: AppSpacing.md),
          SurfaceCard(
            child: EmptyState(
              icon: Icons.cloud_off_outlined,
              title: InsightsStrings.loadFailed,
              message: error is ApiException ? error.message : '',
              action: AppButton.secondary(
                label: InsightsStrings.retry,
                expand: false,
                onPressed: () => ref.invalidate(insightsProvider(_key)),
              ),
            ),
          ),
        ],
        _ => [
          const SizedBox(height: AppSpacing.md),
          const Skeleton(height: 150, radius: 15),
          const SizedBox(height: AppSpacing.sm),
          const Skeleton(height: 220, radius: 15),
        ],
      },
      const SizedBox(height: AppSpacing.lg),
    ];

    return Scaffold(
      appBar: const AppHeaderBar(title: InsightsStrings.title),
      body: RefreshIndicator(
        color: palette.primary,
        backgroundColor: palette.field,
        onRefresh: () => ref.refresh(insightsProvider(_key).future),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
          children: [
            for (final (i, s) in sections.indexed)
              i < 8 ? Entrance(delay: AppMotion.staggered(i), child: s) : s,
          ],
        ),
      ),
    );
  }

  List<Widget> _content(BuildContext context, Insights data) {
    final palette = context.palette;
    final type = context.type;
    final seller = widget.role == InsightsRole.seller;
    final statement = data.table('statement')?.rows ?? const <Json>[];
    final best = data.table(seller ? 'best' : 'products')?.rows ?? const <Json>[];
    final toCollect = data.table('to_collect')?.rows ?? const <Json>[];
    final others = [
      for (final m in data.metrics)
        if (m.key != 'earnings' && m.key != 'commission') m,
    ];
    return [
      Padding(
        padding: const EdgeInsets.only(top: 10),
        child: Text(
          InsightsStrings.period(data.start, data.end),
          style: type.caption.copyWith(color: palette.textSubtle),
        ),
      ),
      const SizedBox(height: AppSpacing.sm),
      _EarningsCard(earnings: data.metric('earnings'), commission: data.metric('commission')),
      const PageSectionHeading(InsightsStrings.atAGlance),
      _MetricGrid(metrics: others),
      for (final s in data.series)
        Padding(
          padding: const EdgeInsets.only(top: AppSpacing.sm),
          child: SurfaceCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(s.title, style: type.cardTitle.copyWith(color: palette.textStrong)),
                const SizedBox(height: 10),
                InsightsBars(series: s, colors: [palette.primary, palette.warm]),
              ],
            ),
          ),
        ),
      PageSectionHeading(
        InsightsStrings.statement,
        action: statement.isEmpty ? null : InsightsStrings.download,
        onAction: statement.isEmpty || _downloading ? null : _download,
      ),
      if (statement.isEmpty)
        const SurfaceCard(
          child: EmptyState(
            icon: Icons.receipt_long_outlined,
            title: InsightsStrings.noSalesTitle,
            message: InsightsStrings.noSalesBody,
          ),
        )
      else ...[
        SurfaceCard(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.card, vertical: 4),
          child: Column(
            children: [
              for (final (i, r) in statement.reversed.take(5).indexed) ...[
                if (i > 0) Divider(height: 1, color: palette.line),
                _SaleRow(row: r),
              ],
            ],
          ),
        ),
        if (statement.length > 5)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              InsightsStrings.more(statement.length - 5),
              style: type.caption.copyWith(color: palette.textSubtle),
            ),
          ),
      ],
      if (best.isNotEmpty) ...[
        PageSectionHeading(seller ? InsightsStrings.sellerBest : InsightsStrings.craftsmanBest),
        SurfaceCard(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.card, vertical: 4),
          child: Column(
            children: [
              for (final (i, r) in best.take(5).indexed) ...[
                if (i > 0) Divider(height: 1, color: palette.line),
                _Line(
                  title: r['title'] as String,
                  detail:
                      '${InsightsStrings.pieces((r['pieces'] as num).round())}, '
                      '${InsightsStrings.orders((r['orders'] as num).round())}',
                  amount: Formats.money((r['value'] as num).round()),
                ),
              ],
            ],
          ),
        ),
      ],
      if (toCollect.isNotEmpty) ...[
        const PageSectionHeading(InsightsStrings.toCollect),
        SurfaceCard(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.card, vertical: 4),
          child: Column(
            children: [
              for (final (i, r) in toCollect.take(5).indexed) ...[
                if (i > 0) Divider(height: 1, color: palette.line),
                _Line(
                  title: r['what'] as String,
                  detail: '${r['job']}, ${r['status']}',
                  amount: InsightsStrings.collect((r['owed'] as num).round()),
                ),
              ],
            ],
          ),
        ),
      ],
      for (final note in data.notes)
        Padding(
          padding: const EdgeInsets.only(top: AppSpacing.md),
          child: Text(note, style: type.caption.copyWith(color: palette.textSubtle)),
        ),
      const SizedBox(height: AppSpacing.md),
      AppButton.primary(
        label: InsightsStrings.downloadStatement,
        icon: Icons.download_rounded,
        loading: _downloading,
        onPressed: _download,
      ),
    ];
  }
}

class _EarningsCard extends StatelessWidget {
  const _EarningsCard({required this.earnings, required this.commission});

  final InsightsMetric? earnings;
  final InsightsMetric? commission;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final e = earnings;
    final c = commission;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: palette.primary,
        borderRadius: BorderRadius.circular(AppRadii.card),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(InsightsStrings.earnings, style: type.label.copyWith(color: palette.onPrimary)),
          const SizedBox(height: 4),
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: e?.value ?? 0),
            duration: AppMotion.slow,
            curve: AppMotion.emphasized,
            builder: (context, v, _) => Text(
              insightValue(v, 'rs'),
              style: type.price.copyWith(fontSize: 32, height: 38 / 32, color: palette.onPrimary),
            ),
          ),
          if (e != null) _Change(metric: e, color: palette.onPrimary),
          const SizedBox(height: 14),
          Container(height: 1, color: palette.onPrimary.withValues(alpha: 0.25)),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: Text(
                  InsightsStrings.commission,
                  style: type.bodySmall.copyWith(color: palette.onPrimary),
                ),
              ),
              Text(
                insightValue(c?.value, 'rs'),
                style: type.bodySmall.copyWith(
                  color: palette.onPrimary,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
          if (c?.hint != null)
            Text(
              c!.hint!,
              style: type.caption.copyWith(color: palette.onPrimary.withValues(alpha: 0.8)),
            ),
        ],
      ),
    );
  }
}

class _MetricGrid extends StatelessWidget {
  const _MetricGrid({required this.metrics});

  final List<InsightsMetric> metrics;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final width = (box.maxWidth - 10) / 2;
      return Wrap(
        spacing: 10,
        runSpacing: 10,
        children: [
          for (final m in metrics)
            SizedBox(
              width: width,
              child: _MetricTile(metric: m),
            ),
        ],
      );
    },
  );
}

class _MetricTile extends StatelessWidget {
  const _MetricTile({required this.metric});

  final InsightsMetric metric;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Semantics(
      label:
          '${metric.label}: ${insightValue(metric.value, metric.unit)}, ${insightChange(metric).$1}',
      excludeSemantics: true,
      child: SurfaceCard(
        radius: 15,
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              insightValue(metric.value, metric.unit),
              style: type.price.copyWith(fontSize: 22, height: 28 / 22, color: palette.primary),
            ),
            const SizedBox(height: 2),
            Text(
              metric.label,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: type.bodySmall.copyWith(color: palette.textStrong),
            ),
            const SizedBox(height: 4),
            _Change(metric: metric, color: palette.textMuted),
          ],
        ),
      ),
    );
  }
}

class _Change extends StatelessWidget {
  const _Change({required this.metric, required this.color});

  final InsightsMetric metric;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final (text, trend) = insightChange(metric);
    final icon = switch (trend) {
      Trend.up => Icons.north_east_rounded,
      Trend.down => Icons.south_east_rounded,
      Trend.flat => Icons.east_rounded,
      Trend.none => null,
    };
    return Row(
      children: [
        if (icon != null) ...[Icon(icon, size: 14, color: color), const SizedBox(width: 4)],
        Flexible(
          child: Text(text, style: context.type.caption.copyWith(color: color)),
        ),
      ],
    );
  }
}

/// One completed sale from the statement table (seller or craftsman shape).
class _SaleRow extends StatelessWidget {
  const _SaleRow({required this.row});

  final Json row;

  @override
  Widget build(BuildContext context) {
    final title = (row['order'] ?? row['sale']) as String;
    final what = (row['items'] ?? row['what']) as String? ?? '';
    final day = Formats.shortDate(DateTime.parse(row['completed'] as String));
    return _Line(
      title: what.isEmpty ? title : what,
      detail: '$title, $day',
      amount: Formats.money((row['earnings'] as num).round()),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.title, required this.detail, required this.amount});

  final String title;
  final String detail;
  final String amount;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 11),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: type.body.copyWith(color: palette.textStrong, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 2),
                Text(detail, style: type.caption.copyWith(color: palette.textSubtle)),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Text(
            amount,
            style: type.bodySmall.copyWith(color: palette.textStrong, fontWeight: FontWeight.w700),
          ),
        ],
      ),
    );
  }
}
