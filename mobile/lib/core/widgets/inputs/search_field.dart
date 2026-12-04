import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../icons/app_icon.dart';

/// Figma "ReCraft / Search field": a 48 px pill with the search icon, a text field and an
/// olive filter button. [activeFilters] puts a count on the filter button.
///
/// With [onTap] set the field is read-only and acts as a button (Explore home opens the
/// results screen); otherwise it edits [controller] and calls [onSubmitted].
class SearchField extends StatelessWidget {
  const SearchField({
    super.key,
    required this.hint,
    this.controller,
    this.onSubmitted,
    this.onChanged,
    this.onTap,
    this.onFilter,
    this.activeFilters = 0,
    this.autofocus = false,
  });

  final String hint;
  final TextEditingController? controller;
  final ValueChanged<String>? onSubmitted;
  final ValueChanged<String>? onChanged;
  final VoidCallback? onTap;
  final VoidCallback? onFilter;
  final int activeFilters;
  final bool autofocus;

  static const _fill = Color(0xFFFCFAF3);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Container(
      height: 48,
      padding: const EdgeInsets.only(left: 16, right: 6),
      decoration: BoxDecoration(
        color: Color.lerp(_fill, palette.field, 0.5),
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: palette.line.withValues(alpha: 0.7)),
      ),
      child: Row(
        children: [
          AppIcon(AppAssets.iconSearch, size: 20, color: palette.textStrong),
          const SizedBox(width: 10),
          Expanded(
            child: TextField(
              controller: controller,
              readOnly: onTap != null,
              onTap: onTap,
              autofocus: autofocus,
              textInputAction: TextInputAction.search,
              onSubmitted: onSubmitted,
              onChanged: onChanged,
              style: type.bodySmall.copyWith(color: palette.textStrong),
              decoration: InputDecoration(
                hintText: hint,
                hintStyle: type.bodySmall.copyWith(color: palette.textSubtle),
                filled: false,
                isDense: true,
                contentPadding: EdgeInsets.zero,
                border: InputBorder.none,
                enabledBorder: InputBorder.none,
                focusedBorder: InputBorder.none,
              ),
            ),
          ),
          if (onFilter != null)
            PressScale(
              pressedScale: 0.9,
              child: Material(
                color: palette.primary,
                shape: const CircleBorder(),
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: onFilter,
                  child: Tooltip(
                    message: 'Filters',
                    child: SizedBox.square(
                      dimension: 36,
                      child: Stack(
                        clipBehavior: Clip.none,
                        alignment: Alignment.center,
                        children: [
                          AppIcon(AppAssets.iconSliders, size: 18, color: palette.field),
                          if (activeFilters > 0)
                            Positioned(
                              top: -2,
                              right: -2,
                              child: CircleAvatar(
                                radius: 8,
                                backgroundColor: palette.accent,
                                child: Text(
                                  '$activeFilters',
                                  style: type.navLabel.copyWith(
                                    color: palette.onAccent,
                                    fontSize: 10,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
