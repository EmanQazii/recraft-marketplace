import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/widgets/buttons/app_button.dart';

import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import 'widgets/notifications_button.dart';

/// A tab whose screens are built in a later phase: its header and a short description of
/// what it will hold.
class TabPlaceholderScreen extends StatelessWidget {
  const TabPlaceholderScreen({
    super.key,
    required this.title,
    required this.heading,
    required this.message,
    required this.icon,
    this.actionLabel,
    this.actionRoute,
  });

  final String title;
  final String heading;
  final String message;
  final IconData icon;

  /// An optional way into what already exists (e.g. purchase requests from Activity).
  final String? actionLabel;
  final String? actionRoute;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: TabHeaderBar(title: title, actions: const [NotificationsButton()]),
      body: Center(
        child: SingleChildScrollView(
          child: EmptyState(
            icon: icon,
            title: heading,
            message: message,
            action: actionLabel == null
                ? null
                : AppButton.secondary(
                    label: actionLabel!,
                    expand: false,
                    onPressed: () => context.push(actionRoute!),
                  ),
          ),
        ),
      ),
    );
  }
}
