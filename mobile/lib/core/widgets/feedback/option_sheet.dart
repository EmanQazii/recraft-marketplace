import 'package:flutter/material.dart';

import '../../constants/app_assets.dart';
import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import '../../theme/tokens/app_dimens.dart';
import '../icons/app_icon.dart';

/// One row of an [showOptionSheet].
class SheetOption<T> {
  const SheetOption({required this.value, required this.label, this.detail, this.selected = false});

  final T value;
  final String label;

  /// A second, smaller line ("Remove this listing from your workspace.").
  final String? detail;

  /// Marks the current choice with a tick instead of the chevron.
  final bool selected;
}

/// Figma option sheets ("Category", "Unit", "Listing options"): a title with a close
/// button, an optional line of explanation, and a list of rows. Completes with the chosen
/// value, or null when closed.
Future<T?> showOptionSheet<T>(
  BuildContext context, {
  required String title,
  required List<SheetOption<T>> options,
  String? message,
}) {
  return showModalBottomSheet<T>(
    context: context,
    useRootNavigator: true,
    isScrollControlled: true,
    showDragHandle: false,
    builder: (context) => _OptionSheet<T>(title: title, message: message, options: options),
  );
}

class _OptionSheet<T> extends StatelessWidget {
  const _OptionSheet({required this.title, required this.options, this.message});

  final String title;
  final String? message;
  final List<SheetOption<T>> options;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return ConstrainedBox(
      constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.8),
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 18, 18, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              SheetTitle(title),
              if (message != null) ...[
                const SizedBox(height: 6),
                Text(message!, style: type.bodySmall.copyWith(color: palette.textSubtle)),
              ],
              const SizedBox(height: AppSpacing.sm),
              Flexible(
                child: ListView.separated(
                  shrinkWrap: true,
                  itemCount: options.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 10),
                  itemBuilder: (context, i) => Entrance(
                    delay: AppMotion.staggered(i.clamp(0, 6)),
                    child: _OptionRow(
                      option: options[i],
                      onTap: () => Navigator.pop(context, options[i].value),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _OptionRow extends StatelessWidget {
  const _OptionRow({required this.option, required this.onTap});

  final SheetOption<Object?> option;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Semantics(
      button: true,
      selected: option.selected,
      child: PressScale(
        child: Material(
          color: option.selected ? palette.selection : palette.background,
          borderRadius: BorderRadius.circular(10),
          child: InkWell(
            borderRadius: BorderRadius.circular(10),
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 44),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            option.label,
                            style: type.label.copyWith(
                              fontWeight: FontWeight.w600,
                              color: palette.textStrong,
                            ),
                          ),
                          if (option.detail != null) ...[
                            const SizedBox(height: 2),
                            Text(
                              option.detail!,
                              style: type.micro.copyWith(color: palette.textSubtle),
                            ),
                          ],
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    if (option.selected)
                      Icon(Icons.check_rounded, size: 18, color: palette.primary)
                    else
                      AppIcon(AppAssets.iconChevronRight, size: 16, color: palette.textStrong),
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

/// A sheet's heading with the Figma close button on the right.
class SheetTitle extends StatelessWidget {
  const SheetTitle(this.title, {super.key});

  final String title;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Semantics(
            header: true,
            child: Text(
              title,
              style: context.type.headline.copyWith(fontSize: 24, color: palette.textStrong),
            ),
          ),
        ),
        IconButton(
          tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
          visualDensity: VisualDensity.compact,
          onPressed: () => Navigator.maybePop(context),
          icon: Icon(Icons.highlight_off_rounded, size: 22, color: palette.textStrong),
        ),
      ],
    );
  }
}
