import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/feedback/segmented_progress.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/domain/capabilities.dart';
import '../../auth/application/session_controller.dart';
import '../application/application_form.dart';
import '../application/application_providers.dart';
import '../apply_strings.dart';
import '../data/application_repository.dart';
import '../domain/provider_profile.dart';
import 'steps/details_step.dart';
import 'steps/review_step.dart';
import 'steps/role_details_step.dart';
import 'steps/role_step.dart';

/// Figma "08 · Provider Application" as one route with four steps: Choose role, Your
/// details, Role details, Review & submit. Phone and email codes and identity documents are
/// left out (future work; providers are verified by admin review). [preselect] opens with a
/// role chosen, e.g. from "Become a Seller" in Studio.
class ApplicationScreen extends ConsumerWidget {
  const ApplicationScreen({super.key, this.preselect});

  final ProfileKind? preselect;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final seed = ref.watch(applicationSeedProvider);
    return switch (seed) {
      AsyncData(:final value) => _ApplicationFlow(seed: value, preselect: preselect),
      AsyncError(:final error) when !seed.isLoading => Scaffold(
        appBar: const AppHeaderBar(title: ApplyStrings.title),
        body: EmptyState(
          icon: Icons.cloud_off_outlined,
          title: ApplyStrings.loadFailed,
          message: error is ApiException ? error.message : '',
          action: AppButton.secondary(
            label: ApplyStrings.retry,
            expand: false,
            onPressed: () => ref.invalidate(applicationSeedProvider),
          ),
        ),
      ),
      _ => const Scaffold(
        appBar: AppHeaderBar(title: ApplyStrings.title),
        body: Center(child: CircularProgressIndicator()),
      ),
    };
  }
}

class _ApplicationFlow extends ConsumerStatefulWidget {
  const _ApplicationFlow({required this.seed, this.preselect});

  final ApplicationSeed seed;
  final ProfileKind? preselect;

  @override
  ConsumerState<_ApplicationFlow> createState() => _ApplicationFlowState();
}

class _ApplicationFlowState extends ConsumerState<_ApplicationFlow> {
  late final _form = ApplicationForm(widget.seed, preselect: widget.preselect);
  // A new key for each visit to a step, so a step leaving and one arriving never share it.
  var _formKey = GlobalKey<FormState>();
  int _step = 0;
  bool _forward = true;
  int _failures = 0;
  bool _submitting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    final name = ref.read(sessionProvider).value?.fullName;
    if (name != null) _form.defaultDisplayName(name);
  }

  @override
  void dispose() {
    _form.dispose();
    super.dispose();
  }

  void _go(int step) {
    FocusScope.of(context).unfocus();
    setState(() {
      _forward = step > _step;
      _step = step;
      _error = null;
      _formKey = GlobalKey<FormState>();
    });
  }

  void _back() => _step == 0 ? context.pop() : _go(_step - 1);

  bool _valid() {
    final ok = _formKey.currentState?.validate() ?? true;
    if (!ok) setState(() => _failures++);
    return ok;
  }

  Future<void> _next() async {
    if (!_valid()) return;
    if (_step < 3) return _go(_step + 1);
    FocusScope.of(context).unfocus();
    setState(() {
      _submitting = true;
      _error = null;
    });
    try {
      await _form.submit(ref.read(applicationRepositoryProvider));
      if (!mounted) return;
      ref.refreshApplications();
      context.pushReplacement(AppRoutes.applicationSubmitted);
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _error = e.message;
          _failures++;
        });
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  Widget _stepBody() => switch (_step) {
    0 => RoleStep(form: _form),
    1 => DetailsStep(form: _form),
    2 => RoleDetailsStep(form: _form),
    _ => ReviewStep(form: _form, onEdit: _go),
  };

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: _step == 0,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _go(_step - 1);
      },
      child: ListenableBuilder(
        listenable: _form,
        builder: (context, _) => Scaffold(
          appBar: AppHeaderBar(title: ApplyStrings.title, onBack: _back),
          body: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.pageGutter,
                  AppSpacing.md,
                  AppSpacing.pageGutter,
                  0,
                ),
                child: SegmentedProgress(steps: ApplyStrings.steps, index: _step),
              ),
              Expanded(
                child: ClipRect(
                  child: AnimatedSwitcher(
                    duration: AppMotion.medium,
                    layoutBuilder: (current, previous) =>
                        Stack(alignment: Alignment.topCenter, children: [...previous, ?current]),
                    switchInCurve: AppMotion.emphasized,
                    switchOutCurve: Curves.easeIn,
                    transitionBuilder: (child, animation) {
                      final incoming = child.key == _formKey;
                      final dx = (incoming == _forward) ? 0.08 : -0.08;
                      return FadeTransition(
                        opacity: animation,
                        child: SlideTransition(
                          position: Tween(
                            begin: Offset(dx, 0),
                            end: Offset.zero,
                          ).animate(animation),
                          child: child,
                        ),
                      );
                    },
                    child: Form(
                      key: _formKey,
                      autovalidateMode: _failures > 0
                          ? AutovalidateMode.onUserInteraction
                          : AutovalidateMode.disabled,
                      child: SingleChildScrollView(
                        padding: const EdgeInsets.fromLTRB(
                          AppSpacing.pageGutter,
                          18,
                          AppSpacing.pageGutter,
                          AppSpacing.lg,
                        ),
                        child: _stepBody(),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
          bottomNavigationBar: BottomActionArea(
            above: FormBanner(message: _error),
            child: Shake(
              trigger: _failures,
              child: AppButton.primary(
                label: _step == 3 ? ApplyStrings.submit : ApplyStrings.continueLabel,
                loading: _submitting,
                onPressed: _step == 0 && _form.role == null ? null : _next,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
