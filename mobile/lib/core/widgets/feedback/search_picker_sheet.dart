import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../inputs/search_field.dart';
import 'option_sheet.dart';

/// One row of a [showSearchPicker].
class PickerItem<T> {
  const PickerItem({required this.value, required this.label, this.detail});

  final T value;
  final String label;

  /// A second, smaller line ("Punjab").
  final String? detail;
}

/// A tall sheet with a search box over a long list (cities, banks...). Typing filters by
/// label; the matched part is highlighted and the current choice carries a tick.
///
/// [searchExtra] adds rows that only show while searching (for example cities from other
/// provinces). [onCustom] adds a "Use “query”" row when the text matches nothing exactly,
/// for names that are not in the list; its result is returned as the sheet's value.
Future<T?> showSearchPicker<T>(
  BuildContext context, {
  required String title,
  required String searchHint,
  required List<PickerItem<T>> items,
  List<PickerItem<T>> searchExtra = const [],
  String? selectedLabel,
  String emptyMessage = 'Nothing matches your search.',
  T Function(String query)? onCustom,
  String Function(String query)? customLabel,
}) {
  return showModalBottomSheet<T>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    showDragHandle: false,
    builder: (context) => _SearchPickerSheet<T>(
      title: title,
      searchHint: searchHint,
      items: items,
      searchExtra: searchExtra,
      selectedLabel: selectedLabel,
      emptyMessage: emptyMessage,
      onCustom: onCustom,
      customLabel: customLabel,
    ),
  );
}

class _SearchPickerSheet<T> extends StatefulWidget {
  const _SearchPickerSheet({
    required this.title,
    required this.searchHint,
    required this.items,
    required this.searchExtra,
    required this.selectedLabel,
    required this.emptyMessage,
    required this.onCustom,
    required this.customLabel,
  });

  final String title;
  final String searchHint;
  final List<PickerItem<T>> items;
  final List<PickerItem<T>> searchExtra;
  final String? selectedLabel;
  final String emptyMessage;
  final T Function(String query)? onCustom;
  final String Function(String query)? customLabel;

  @override
  State<_SearchPickerSheet<T>> createState() => _SearchPickerSheetState<T>();
}

class _SearchPickerSheetState<T> extends State<_SearchPickerSheet<T>> {
  final _search = TextEditingController();
  String _query = '';

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  List<PickerItem<T>> get _visible {
    final q = _query.trim().toLowerCase();
    if (q.isEmpty) return widget.items;
    bool hit(PickerItem<T> i) => i.label.toLowerCase().contains(q);
    int rank(PickerItem<T> i) => i.label.toLowerCase().startsWith(q) ? 0 : 1;
    final own = widget.items.where(hit).toList()..sort((a, b) => rank(a) - rank(b));
    final seen = own.map((i) => i.label).toSet();
    final extra = widget.searchExtra.where((i) => hit(i) && !seen.contains(i.label)).toList()
      ..sort((a, b) => rank(a) - rank(b));
    return [...own, ...extra];
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final visible = _visible;
    final query = _query.trim();
    final exact = visible.any((i) => i.label.toLowerCase() == query.toLowerCase());
    final showCustom = widget.onCustom != null && query.length >= 2 && !exact;
    final rows = visible.length + (showCustom ? 1 : 0);

    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SizedBox(
        height: MediaQuery.sizeOf(context).height * 0.85,
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 18, 18, 0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SheetTitle(widget.title),
                const SizedBox(height: AppSpacing.sm),
                SearchField(
                  hint: widget.searchHint,
                  controller: _search,
                  autofocus: true,
                  onChanged: (v) => setState(() => _query = v),
                ),
                const SizedBox(height: AppSpacing.sm),
                Expanded(
                  child: rows == 0
                      ? Padding(
                          padding: const EdgeInsets.only(top: AppSpacing.lg),
                          child: Text(
                            widget.emptyMessage,
                            textAlign: TextAlign.center,
                            style: type.bodySmall.copyWith(color: palette.textSubtle),
                          ),
                        )
                      : ListView.separated(
                          keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
                          padding: const EdgeInsets.only(bottom: AppSpacing.md),
                          itemCount: rows,
                          separatorBuilder: (_, _) => const SizedBox(height: 6),
                          itemBuilder: (context, i) {
                            if (i == visible.length) {
                              return _Row(
                                label: widget.customLabel?.call(query) ?? 'Use “$query”',
                                detail: null,
                                query: '',
                                selected: false,
                                icon: Icons.add_location_alt_outlined,
                                onTap: () => Navigator.pop(context, widget.onCustom!(query)),
                              );
                            }
                            final item = visible[i];
                            return _Row(
                              label: item.label,
                              detail: item.detail,
                              query: query,
                              selected: item.label == widget.selectedLabel,
                              onTap: () => Navigator.pop(context, item.value),
                            );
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

class _Row extends StatelessWidget {
  const _Row({
    required this.label,
    required this.detail,
    required this.query,
    required this.selected,
    required this.onTap,
    this.icon,
  });

  final String label;
  final String? detail;
  final String query;
  final bool selected;
  final VoidCallback onTap;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    final base = type.label.copyWith(fontWeight: FontWeight.w500, color: palette.textStrong);
    final strong = base.copyWith(fontWeight: FontWeight.w700, color: palette.primary);

    final start = query.isEmpty ? -1 : label.toLowerCase().indexOf(query.toLowerCase());
    final text = start < 0
        ? TextSpan(text: label, style: base)
        : TextSpan(
            style: base,
            children: [
              TextSpan(text: label.substring(0, start)),
              TextSpan(text: label.substring(start, start + query.length), style: strong),
              TextSpan(text: label.substring(start + query.length)),
            ],
          );

    return Semantics(
      button: true,
      selected: selected,
      child: Material(
        color: selected ? palette.selection : palette.background,
        borderRadius: BorderRadius.circular(10),
        child: InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: onTap,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 48),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              child: Row(
                children: [
                  if (icon != null) ...[
                    Icon(icon, size: 18, color: palette.primary),
                    const SizedBox(width: 10),
                  ],
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text.rich(text),
                        if (detail != null) ...[
                          const SizedBox(height: 2),
                          Text(detail!, style: type.micro.copyWith(color: palette.textSubtle)),
                        ],
                      ],
                    ),
                  ),
                  if (selected) Icon(Icons.check_rounded, size: 18, color: palette.primary),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
