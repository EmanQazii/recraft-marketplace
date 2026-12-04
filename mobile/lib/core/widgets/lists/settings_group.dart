import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// One row of a [SettingsGroup]: a label, an optional [trailing] (badge, status) and a
/// chevron. [onTap] null shows the row without a chevron.
class SettingsRow {
  const SettingsRow({required this.label, this.onTap, this.trailing, this.semanticsHint});

  final String label;
  final VoidCallback? onTap;
  final Widget? trailing;
  final String? semanticsHint;
}

/// A titled list of rows in a cream card (Figma "My Account", "Preferences", "About").
class SettingsGroup extends StatelessWidget {
  const SettingsGroup({super.key, required this.title, required this.rows});

  final String title;
  final List<SettingsRow> rows;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            title,
            style: context.type.headline.copyWith(color: palette.textStrong, fontSize: 22),
          ),
        ),
        const SizedBox(height: 7),
        DecoratedBox(
          decoration: BoxDecoration(
            color: palette.field,
            borderRadius: BorderRadius.circular(AppRadii.field),
            border: Border.all(color: palette.line),
          ),
          child: Material(
            type: MaterialType.transparency,
            clipBehavior: Clip.antiAlias,
            borderRadius: BorderRadius.circular(AppRadii.field),
            child: Column(
              children: [
                for (final (i, row) in rows.indexed) ...[
                  if (i > 0)
                    Divider(
                      height: 1,
                      thickness: 1,
                      color: palette.line.withValues(alpha: 0.6),
                      indent: 13,
                      endIndent: 13,
                    ),
                  _Row(row: row),
                ],
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.row});

  final SettingsRow row;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Semantics(
      button: row.onTap != null,
      hint: row.semanticsHint,
      child: InkWell(
        onTap: row.onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: AppSizes.tapTarget),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    row.label,
                    style: context.type.label.copyWith(
                      color: palette.textStrong,
                      fontSize: 15,
                      height: 1.23,
                    ),
                  ),
                ),
                if (row.trailing != null) ...[const SizedBox(width: AppSpacing.xs), row.trailing!],
                if (row.onTap != null) ...[
                  const SizedBox(width: AppSpacing.xs),
                  AppIcon(AppAssets.iconChevronRight, size: 17, color: palette.textStrong),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
