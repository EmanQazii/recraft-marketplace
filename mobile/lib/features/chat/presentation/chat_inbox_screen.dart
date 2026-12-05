import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/filter_dropdown.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../shell/presentation/widgets/notifications_button.dart';
import '../application/chat_providers.dart';
import '../chat_strings.dart';
import '../domain/conversation.dart';
import 'widgets/conversation_tile.dart';

/// Which threads the inbox shows.
enum InboxFilter {
  all(ChatStrings.all),
  unread(ChatStrings.unread),
  buying(ChatStrings.buying),
  selling(ChatStrings.selling);

  const InboxFilter(this.label);

  final String label;

  bool accepts(Conversation c) => switch (this) {
    all => true,
    unread => c.unread > 0,
    buying => !c.iAmProvider,
    selling => c.iAmProvider,
  };
}

/// Figma "Chat Inbox": every thread, most recent first, with search and a filter.
class ChatInboxScreen extends ConsumerStatefulWidget {
  const ChatInboxScreen({super.key});

  @override
  ConsumerState<ChatInboxScreen> createState() => _ChatInboxScreenState();
}

class _ChatInboxScreenState extends ConsumerState<ChatInboxScreen> {
  var _filter = InboxFilter.all;
  var _search = '';

  bool _matches(Conversation c) {
    if (!_filter.accepts(c)) return false;
    final q = _search.trim().toLowerCase();
    if (q.isEmpty) return true;
    return [
      c.otherName,
      c.label,
      c.lastMessage?.body ?? '',
    ].any((text) => text.toLowerCase().contains(q));
  }

  @override
  Widget build(BuildContext context) {
    final conversations = ref.watch(conversationsProvider);
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.md,
      AppSpacing.pageGutter,
      22,
    );
    return Scaffold(
      appBar: const TabHeaderBar(title: ChatStrings.chat, actions: [NotificationsButton()]),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 8, AppSpacing.pageGutter, 0),
            child: Column(
              children: [
                SearchField(
                  hint: ChatStrings.search,
                  onChanged: (text) => setState(() => _search = text),
                  onSubmitted: (text) => setState(() => _search = text),
                ),
                const SizedBox(height: 8),
                FilterDropdown<InboxFilter>(
                  value: _filter,
                  options: InboxFilter.values,
                  labelOf: (f) => f.label,
                  sheetTitle: ChatStrings.filterTitle,
                  onChanged: (f) => setState(() => _filter = f),
                ),
              ],
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: context.palette.primary,
              onRefresh: () => ref.refresh(conversationsProvider.future),
              child: switch (conversations) {
                AsyncData(:final value) when value.isEmpty => ListView(
                  children: const [
                    SizedBox(height: AppSpacing.xxl),
                    EmptyState(
                      icon: Icons.forum_outlined,
                      title: ChatStrings.emptyTitle,
                      message: ChatStrings.emptyBody,
                    ),
                  ],
                ),
                AsyncData(:final value) => _List(
                  padding: padding,
                  conversations: value.where(_matches).toList(),
                ),
                AsyncError(:final error) => ListView(
                  children: [
                    const SizedBox(height: AppSpacing.xxl),
                    EmptyState(
                      icon: Icons.cloud_off_outlined,
                      title: ChatStrings.loadFailed,
                      message: error is ApiException ? error.message : '',
                      action: AppButton.secondary(
                        label: ChatStrings.retry,
                        expand: false,
                        onPressed: () => ref.invalidate(conversationsProvider),
                      ),
                    ),
                  ],
                ),
                _ => ListView.separated(
                  padding: padding,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: 4,
                  separatorBuilder: (_, _) => const SizedBox(height: 13),
                  itemBuilder: (_, _) => const Skeleton(height: 84, radius: 15),
                ),
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _List extends StatelessWidget {
  const _List({required this.padding, required this.conversations});

  final EdgeInsets padding;
  final List<Conversation> conversations;

  @override
  Widget build(BuildContext context) {
    if (conversations.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: AppSpacing.xl),
          EmptyState(
            icon: Icons.search_off_rounded,
            title: ChatStrings.noMatches,
            message: ChatStrings.noMatchesBody,
          ),
        ],
      );
    }
    return ListView.separated(
      padding: padding,
      physics: const AlwaysScrollableScrollPhysics(),
      itemCount: conversations.length,
      separatorBuilder: (_, _) => const SizedBox(height: 13),
      itemBuilder: (context, i) {
        final c = conversations[i];
        return Entrance(
          key: ValueKey(c.id),
          delay: AppMotion.staggered(i.clamp(0, 8)),
          child: ConversationTile(
            conversation: c,
            onTap: () => context.push(AppRoutes.conversation(c.id)),
          ),
        );
      },
    );
  }
}
