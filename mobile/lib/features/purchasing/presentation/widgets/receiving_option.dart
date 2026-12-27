import 'package:flutter/material.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/selection/selection_mark.dart';

/// Figma "Receiving preference" card: icon, title, explanation, the fee or why it is not
/// offered, and a radio. Unavailable options are dimmed and cannot be chosen.
class ReceivingOption extends StatelessWidget {
  const ReceivingOption({
    super.key,
    required this.icon,
    required this.title,
    required this.body,
    required this.selected,
    required this.available,
    required this.onTap,
    this.trailingNote,
    this.unavailableNote,
  });

  final IconData icon;
  final String title;
  final String body;
  final bool selected;
  final bool available;
  final VoidCallback onTap;

  /// The fee ("Free", "+ PKR 400 delivery").
  final String? trailingNote;

  /// Why it is not offered, shown in terracotta.
  final String? unavailableNote;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Semantics(
      selected: selected,
      enabled: available,
      inMutuallyExclusiveGroup: true,
      button: true,
      child: AnimatedOpacity(
        duration: AppMotion.fast,
        opacity: available ? 1 : 0.75,
        child: AnimatedContainer(
          duration: AppMotion.medium,
          curve: AppMotion.emphasized,
          decoration: BoxDecoration(
            color: selected ? palette.selection : palette.surface,
            borderRadius: BorderRadius.circular(AppRadii.field),
            border: Border.all(
              color: selected ? palette.primary : Colors.transparent,
              width: AppSizes.focusWidth,
            ),
            boxShadow: selected ? null : AppShadows.soft,
          ),
          child: Material(
            type: MaterialType.transparency,
            child: InkWell(
              borderRadius: BorderRadius.circular(AppRadii.field),
              onTap: available ? onTap : null,
              child: Padding(
                padding: const EdgeInsets.all(13),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(icon, size: 20, color: palette.textStrong),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  title,
                                  style: type.label.copyWith(
                                    fontSize: 15,
                                    color: palette.textStrong,
                                  ),
                                ),
                              ),
                              if (trailingNote != null)
                                Text(
                                  trailingNote!,
                                  style: type.micro.copyWith(
                                    fontWeight: FontWeight.w600,
                                    color: palette.primary,
                                  ),
                                ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(body, style: type.micro.copyWith(color: palette.textSubtle)),
                          if (unavailableNote != null) ...[
                            const SizedBox(height: 4),
                            Text(
                              unavailableNote!,
                              style: type.micro.copyWith(
                                color: palette.accent,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    SelectionMark(selected: selected, shape: SelectionShape.circle),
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
