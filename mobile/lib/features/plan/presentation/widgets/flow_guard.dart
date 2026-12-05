import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/feedback/empty_state.dart';
import '../../../../core/widgets/navigation/app_bars.dart';

/// Shown by a flow screen opened with no project being planned (for example after the
/// app was restarted on it): a way back to the Plan tab.
class FlowGuard extends StatelessWidget {
  const FlowGuard({super.key, required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppHeaderBar(title: title),
      body: Center(
        child: EmptyState(
          icon: Icons.architecture_outlined,
          title: 'Pick a project first',
          message: 'Choose a project idea to plan, then come back here.',
          action: AppButton.secondary(
            label: 'Go to Plan',
            expand: false,
            onPressed: () => context.go(AppRoutes.plan),
          ),
        ),
      ),
    );
  }
}
