import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/widgets/cards/surface_card.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../chat_strings.dart';
import '../../domain/conversation.dart';

/// Figma "Related item": what the thread is about, with a link to open it.
class RelatedItemCard extends StatelessWidget {
  const RelatedItemCard({super.key, required this.conversation, required this.onView});

  final Conversation conversation;
  final VoidCallback onView;

  String get _icon => switch (conversation.context) {
    ChatContext.listing || ChatContext.order => AppAssets.iconBox,
    ChatContext.product => AppAssets.iconStore,
    ChatContext.job || ChatContext.request => AppAssets.iconTool,
  };

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final style = context.type.label.copyWith(height: 1.24, fontWeight: FontWeight.w700);
    return SurfaceCard(
      padding: const EdgeInsets.all(10),
      child: Row(
        children: [
          Container(
            width: 68,
            height: 64,
            decoration: BoxDecoration(
              color: palette.highlight,
              borderRadius: BorderRadius.circular(10),
            ),
            alignment: Alignment.center,
            child: AppIcon(_icon, size: 28, color: palette.textStrong),
          ),
          const SizedBox(width: 11),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  ChatStrings.related(conversation.context),
                  style: style.copyWith(fontSize: 10, color: palette.primary),
                ),
                const SizedBox(height: 3),
                Text(
                  conversation.label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: style.copyWith(fontSize: 15, color: palette.textStrong),
                ),
                const SizedBox(height: 3),
                InkWell(
                  onTap: onView,
                  borderRadius: BorderRadius.circular(8),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(minHeight: 26),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          ChatStrings.viewLabel(conversation.context),
                          style: style.copyWith(fontSize: 13, color: palette.primary),
                        ),
                        const SizedBox(width: 5),
                        AppIcon(AppAssets.iconChevronRight, size: 14, color: palette.textStrong),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
