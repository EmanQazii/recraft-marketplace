import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../application/notification_feed.dart';
import '../application/notification_router.dart';
import '../domain/app_notification.dart';
import '../notifications_strings.dart';

/// Marks [notification] read in its feed and opens what it is about.
Future<void> openNotification(
  BuildContext context,
  WidgetRef ref,
  NotificationQuery query,
  AppNotification notification,
) async {
  unawaited(ref.read(notificationFeedProvider(query).notifier).markRead(notification));
  try {
    final route = await ref.read(notificationRouterProvider).routeFor(notification);
    if (route != null && context.mounted) await context.push(route);
  } on Object {
    if (!context.mounted) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(const SnackBar(content: Text(NotificationsStrings.openFailed)));
  }
}
