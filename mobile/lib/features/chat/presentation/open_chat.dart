import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/network/api_exception.dart';
import '../chat_strings.dart';
import '../data/chat_repository.dart';
import '../domain/conversation.dart';

var _opening = false;

/// "Open Chat" on a listing, product, order, job or request: opens (or finds) the thread
/// with the other side and shows it. A customer opening a request names the craftsman.
Future<void> openChat(
  BuildContext context,
  WidgetRef ref,
  ChatContext about,
  int id, {
  int? craftsmanId,
}) async {
  if (_opening) return;
  _opening = true;
  final messenger = ScaffoldMessenger.of(context);
  try {
    final conversation = await ref
        .read(chatRepositoryProvider)
        .open(about, id, craftsmanId: craftsmanId);
    if (context.mounted) await context.push(AppRoutes.conversation(conversation.id));
  } on Object catch (error) {
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(content: Text(error is ApiException ? error.message : ChatStrings.openFailed)),
      );
  } finally {
    _opening = false;
  }
}
