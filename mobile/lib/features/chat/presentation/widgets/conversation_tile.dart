import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/utils/formatters.dart';
import '../../../../core/widgets/avatar/initials_avatar.dart';
import '../../../../core/widgets/feedback/unread_dot.dart';
import '../../../notifications/presentation/widgets/feed_card.dart';
import '../../../notifications/presentation/widgets/feed_text.dart';
import '../../chat_strings.dart';
import '../../domain/conversation.dart';

/// Figma inbox row: avatar, name and time, "Seller · Fir Wood Offcuts", the last message
/// and the unread dot.
class ConversationTile extends StatelessWidget {
  const ConversationTile({super.key, required this.conversation, required this.onTap});

  final Conversation conversation;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final text = FeedText.of(context);
    final c = conversation;
    final when = c.lastMessageAt ?? c.lastMessage?.createdAt;
    final preview = c.lastMessage == null
        ? ChatStrings.firstMessage
        : '${c.lastMessage!.mine ? 'You: ' : ''}${c.lastMessage!.body}';
    return Semantics(
      button: true,
      child: FeedCard(
        onTap: onTap,
        padding: const EdgeInsets.all(11),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            InitialsAvatar(name: c.otherName),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          c.otherName,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: text.title.copyWith(height: 1.24),
                        ),
                      ),
                      if (when != null) ...[
                        const SizedBox(width: 7),
                        Text(Formats.stamp(when), style: text.time.copyWith(fontSize: 11)),
                      ],
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${ChatStrings.role(c.otherRole)} · ${c.label}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: text.kind.copyWith(height: 1.24),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          preview,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: text.body.copyWith(
                            height: 1.24,
                            color: c.unread > 0 ? palette.textStrong : null,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      UnreadDot(visible: c.unread > 0),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
