import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';

/// Figma "Message bubble": sand on the right for the user's own messages, cream on the
/// left for the other person's, with the time underneath. [status] replaces the time
/// while sending or after a failure.
class MessageBubble extends StatelessWidget {
  const MessageBubble({
    super.key,
    required this.body,
    required this.mine,
    required this.meta,
    this.failed = false,
    this.pending = false,
    this.onTap,
  });

  final String body;
  final bool mine;

  /// "4:18 pm", "Sending…" or the failure note.
  final String meta;
  final bool failed;
  final bool pending;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final style = context.type.label.copyWith(height: 1.24);
    final bubble = Container(
      constraints: const BoxConstraints(maxWidth: 263),
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 8),
      decoration: BoxDecoration(
        color: mine ? palette.sand : palette.field,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: failed ? palette.accent : palette.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            body,
            style: style.copyWith(fontWeight: FontWeight.w400, color: palette.textStrong),
          ),
          const SizedBox(height: 4),
          Text(
            meta,
            style: style.copyWith(
              fontSize: 11,
              fontWeight: FontWeight.w500,
              color: failed ? palette.accent : palette.textSubtle,
            ),
          ),
        ],
      ),
    );
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: AnimatedOpacity(
        opacity: pending ? 0.7 : 1,
        duration: const Duration(milliseconds: 200),
        child: onTap == null ? bubble : GestureDetector(onTap: onTap, child: bubble),
      ),
    );
  }
}
