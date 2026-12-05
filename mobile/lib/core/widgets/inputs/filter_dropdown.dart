import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../feedback/option_sheet.dart';
import '../icons/app_icon.dart';

/// Figma "Go · filter": a full-width cream field showing the current choice ("All
/// Activity") with a chevron. Tapping opens an option sheet; the label cross-fades to the
/// new choice.
class FilterDropdown<T> extends StatelessWidget {
  const FilterDropdown({
    super.key,
    required this.value,
    required this.options,
    required this.labelOf,
    required this.sheetTitle,
    required this.onChanged,
  });

  final T value;
  final List<T> options;
  final String Function(T value) labelOf;
  final String sheetTitle;
  final ValueChanged<T> onChanged;

  Future<void> _choose(BuildContext context) async {
    final picked = await showOptionSheet<T>(
      context,
      title: sheetTitle,
      options: [
        for (final option in options)
          SheetOption(value: option, label: labelOf(option), selected: option == value),
      ],
    );
    if (picked != null && picked != value) onChanged(picked);
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final label = labelOf(value);
    return Semantics(
      button: true,
      label: '$sheetTitle: $label',
      excludeSemantics: true,
      child: PressScale(
        pressedScale: 0.98,
        child: Material(
          color: palette.field,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
            side: BorderSide(color: palette.line),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: () => _choose(context),
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 42),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                child: Row(
                  children: [
                    Expanded(
                      child: AnimatedSwitcher(
                        duration: AppMotion.fast,
                        layoutBuilder: (current, previous) => Stack(
                          alignment: Alignment.centerLeft,
                          children: [...previous, ?current],
                        ),
                        child: Text(
                          label,
                          key: ValueKey(label),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: context.type.label.copyWith(
                            fontWeight: FontWeight.w700,
                            height: 1.23,
                            color: palette.primary,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    AppIcon(AppAssets.iconChevronDown, size: 17, color: palette.textStrong),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
