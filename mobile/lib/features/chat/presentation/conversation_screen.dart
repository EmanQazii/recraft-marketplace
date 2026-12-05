import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/constants/app_strings.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/utils/formatters.dart';
import '../../../core/widgets/avatar/initials_avatar.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../application/chat_providers.dart';
import '../application/chat_router.dart';
import '../chat_strings.dart';
import '../domain/conversation.dart';
import 'widgets/message_bubble.dart';
import 'widgets/message_composer.dart';
import 'widgets/related_item_card.dart';

/// Figma "Chat Conversation": the other person, what the thread is about, the messages by
/// day and the composer. New messages arrive by polling every few seconds.
class ConversationScreen extends ConsumerWidget {
  const ConversationScreen({super.key, required this.id});

  final int id;

  Future<void> _view(BuildContext context, WidgetRef ref, Conversation c) async {
    try {
      final route = await ref.read(chatRouterProvider).relatedRoute(c);
      if (context.mounted) await context.push(route);
    } on Object {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(const SnackBar(content: Text(ChatStrings.openFailed)));
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final header = ref.watch(conversationProvider(id));
    final thread = ref.watch(threadProvider(id));
    final conversation = header.value;
    return Scaffold(
      appBar: _ThreadHeader(conversation: conversation),
      body: Column(
        children: [
          Expanded(
            child: switch ((header, thread)) {
              (AsyncError(:final error), _) || (_, AsyncError(:final error)) => Center(
                child: SingleChildScrollView(
                  child: EmptyState(
                    icon: Icons.forum_outlined,
                    title: ChatStrings.threadFailed,
                    message: error is ApiException ? error.message : '',
                    action: AppButton.secondary(
                      label: ChatStrings.retry,
                      expand: false,
                      onPressed: () => ref
                        ..invalidate(conversationProvider(id))
                        ..invalidate(threadProvider(id)),
                    ),
                  ),
                ),
              ),
              (AsyncData(value: final c), AsyncData(value: final state)) => _Thread(
                conversation: c,
                state: state,
                onView: () => _view(context, ref, c),
                onLoadOlder: () => ref.read(threadProvider(id).notifier).loadOlder(),
                onRetry: (p) => ref.read(threadProvider(id).notifier).retry(p),
              ),
              _ => const _ThreadSkeleton(),
            },
          ),
          MessageComposer(
            onSend: (text) {
              HapticFeedback.lightImpact();
              ref.read(threadProvider(id).notifier).send(text);
            },
          ),
        ],
      ),
    );
  }
}

/// The olive header: back, avatar, name and role.
class _ThreadHeader extends StatelessWidget implements PreferredSizeWidget {
  const _ThreadHeader({required this.conversation});

  final Conversation? conversation;

  @override
  Size get preferredSize => const Size.fromHeight(68);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final c = conversation;
    final style = context.type.label.copyWith(height: 1.24, color: palette.field);
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light.copyWith(statusBarColor: Colors.transparent),
      child: ColoredBox(
        color: palette.primary,
        child: SafeArea(
          bottom: false,
          child: SizedBox(
            height: 68,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.pageGutter),
              child: Row(
                children: [
                  PressScale(
                    pressedScale: 0.9,
                    child: Material(
                      color: palette.field,
                      shape: CircleBorder(side: BorderSide(color: palette.line)),
                      child: InkWell(
                        customBorder: const CircleBorder(),
                        onTap: () => context.pop(),
                        child: Tooltip(
                          message: AppStrings.back,
                          child: SizedBox.square(
                            dimension: 39,
                            child: Center(
                              child: AppIcon(
                                AppAssets.iconArrowLeft,
                                size: 20,
                                color: palette.textStrong,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  if (c != null) ...[
                    Entrance.pop(child: InitialsAvatar(name: c.otherName, size: 40)),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Entrance(
                        offset: const Offset(-12, 0),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              c.otherName,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: style.copyWith(fontSize: 17, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(height: 3),
                            Text(
                              ChatStrings.role(c.otherRole),
                              style: style.copyWith(fontSize: 13, fontWeight: FontWeight.w400),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _Thread extends StatelessWidget {
  const _Thread({
    required this.conversation,
    required this.state,
    required this.onView,
    required this.onLoadOlder,
    required this.onRetry,
  });

  final Conversation conversation;
  final ThreadState state;
  final VoidCallback onView;
  final VoidCallback onLoadOlder;
  final ValueChanged<PendingMessage> onRetry;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final now = DateTime.now();
    // Built oldest first, shown in a reversed list so the newest sits above the composer.
    final rows = <Widget>[
      RelatedItemCard(conversation: conversation, onView: onView),
      if (conversation.phoneNote != null)
        Text(
          conversation.phoneNote!,
          textAlign: TextAlign.center,
          style: context.type.micro.copyWith(color: palette.textSubtle),
        ),
      if (state.hasOlder)
        Center(
          child: state.loadingOlder
              ? SizedBox.square(
                  dimension: 22,
                  child: CircularProgressIndicator(strokeWidth: 2, color: palette.primary),
                )
              : TextButton(onPressed: onLoadOlder, child: const Text(ChatStrings.earlier)),
        ),
    ];
    DateTime? lastDay;
    for (final m in state.messages) {
      final local = m.createdAt.toLocal();
      final day = DateTime(local.year, local.month, local.day);
      if (day != lastDay) {
        lastDay = day;
        rows.add(_DaySeparator(Formats.chatDay(m.createdAt, now: now)));
      }
      final bubble = MessageBubble(
        key: ValueKey('m${m.id}'),
        body: m.body,
        mine: m.mine,
        meta: Formats.time(m.createdAt),
      );
      // Only messages that just arrived slide in; history appears as it is.
      rows.add(
        now.difference(m.createdAt).inSeconds < 15
            ? Entrance(offset: Offset(m.mine ? 16 : -16, 8), child: bubble)
            : bubble,
      );
    }
    if (state.pending.isNotEmpty &&
        (lastDay == null || lastDay != DateTime(now.year, now.month, now.day))) {
      rows.add(_DaySeparator(Formats.chatDay(now, now: now)));
    }
    for (final p in state.pending) {
      rows.add(
        Entrance(
          key: ValueKey('p${p.localId}'),
          offset: const Offset(16, 8),
          child: MessageBubble(
            body: p.body,
            mine: true,
            pending: !p.failed,
            failed: p.failed,
            meta: p.failed ? ChatStrings.sendFailed : 'Sending…',
            onTap: p.failed ? () => onRetry(p) : null,
          ),
        ),
      );
    }
    final shown = rows.reversed.toList();
    return NotificationListener<ScrollNotification>(
      onNotification: (scroll) {
        if (scroll.metrics.extentAfter < 200 && state.hasOlder) onLoadOlder();
        return false;
      },
      // Reversed so the newest stays above the composer; shrink-wrapped at the top so a
      // short thread starts under the header, as in Figma.
      child: Align(
        alignment: Alignment.topCenter,
        child: ListView.separated(
          reverse: true,
          shrinkWrap: true,
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 16, AppSpacing.pageGutter, 16),
          itemCount: shown.length,
          separatorBuilder: (_, _) => const SizedBox(height: 12),
          itemBuilder: (_, i) => shown[i],
        ),
      ),
    );
  }
}

class _DaySeparator extends StatelessWidget {
  const _DaySeparator(this.label);

  final String label;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Text(
        label,
        style: context.type.label.copyWith(
          fontSize: 12,
          height: 1.24,
          color: context.palette.textSubtle,
        ),
      ),
    );
  }
}

class _ThreadSkeleton extends StatelessWidget {
  const _ThreadSkeleton();

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(AppSpacing.pageGutter),
      physics: const NeverScrollableScrollPhysics(),
      children: const [
        Skeleton(height: 86, radius: 15),
        SizedBox(height: 24),
        Align(
          alignment: Alignment.centerRight,
          child: Skeleton(height: 52, width: 220, radius: 12),
        ),
        SizedBox(height: 12),
        Align(alignment: Alignment.centerLeft, child: Skeleton(height: 52, width: 200, radius: 12)),
      ],
    );
  }
}
