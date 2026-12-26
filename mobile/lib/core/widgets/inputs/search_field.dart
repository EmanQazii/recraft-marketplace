import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// The search bar: a light raised well with the search icon, a text field and a
/// rounded-square olive filter button. [activeFilters] puts a count on the filter button.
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

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Container(
      height: 50,
      padding: const EdgeInsets.only(left: 16, right: 6),
      decoration: BoxDecoration(
        color: palette.well,
        borderRadius: BorderRadius.circular(AppRadii.field),
        boxShadow: AppShadows.raised,
      ),
      child: Row(
        children: [
          AppIcon(AppAssets.iconSearch, size: 20, color: palette.textSubtle),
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
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                child: InkWell(
                  borderRadius: BorderRadius.circular(10),
                  onTap: onFilter,
                  child: Tooltip(
                    message: 'Filters',
                    child: SizedBox.square(
                      dimension: 38,
                      child: Stack(
                        clipBehavior: Clip.none,
                        alignment: Alignment.center,
                        children: [
                          AppIcon(AppAssets.iconSliders, size: 18, color: palette.onPrimary),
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
