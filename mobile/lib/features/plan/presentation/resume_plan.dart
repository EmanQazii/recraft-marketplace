import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/network/api_exception.dart';
import '../application/plan_flow.dart';
import '../data/plan_repository.dart';
import '../domain/plan_result.dart';
import 'widgets/plan_navigation.dart';

/// "Continue" on a saved project: its quotes once a request was sent, otherwise the plan is
/// picked up where it was left (project and sizes) and checked again on Material Matching.
Future<void> continuePlan(BuildContext context, WidgetRef ref, SavedPlanCard card) async {
  final request = card.request;
  if (request != null) {
    context.openQuoteRequest(request.id);
    return;
  }
  final repository = ref.read(planRepositoryProvider);
  final messenger = ScaffoldMessenger.of(context);
  final navigator = Navigator.of(context, rootNavigator: true);
  unawaited(
    showDialog<void>(
      context: context,
      useRootNavigator: true,
      barrierDismissible: false,
      builder: (_) => const Center(child: CircularProgressIndicator()),
    ),
  );
  try {
    final project = repository.project(card.slug);
    final saved = repository.plan(card.id);
    await Future.wait([project, saved]); // both errors are handled; the first is thrown
    ref.read(planFlowProvider.notifier).resume(await project, await saved);
    navigator.pop();
    if (context.mounted) await context.push(AppRoutes.materialMatching);
  } on Object catch (error) {
    navigator.pop();
    messenger.showSnackBar(
      SnackBar(content: Text(error is ApiException ? error.message : 'Could not open project')),
    );
  }
}
