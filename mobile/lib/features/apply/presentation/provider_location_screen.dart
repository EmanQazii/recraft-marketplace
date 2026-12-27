import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/forms/form_submitter.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/cards/form_section.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/form_banner.dart';
import '../../../core/widgets/forms/app_text_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../account/domain/capabilities.dart';
import '../../seller/application/seller_providers.dart';
import '../application/application_form.dart';
import '../application/application_providers.dart';
import '../apply_strings.dart';
import '../data/application_repository.dart';
import '../domain/provider_profile.dart';
import 'widgets/city_fields.dart';
import 'widgets/location_field.dart';

/// Changes an approved seller's pickup point or a craftsman's workshop, with the same fields
/// as the application. Opened from Profile & Settings and from the listing form.
class ProviderLocationScreen extends ConsumerWidget {
  const ProviderLocationScreen({super.key, required this.kind});

  final ProfileKind kind;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(providerProfileProvider(kind));
    final title = ApplyStrings.point(kind);
    return switch (profile) {
      AsyncData(:final value?) => _LocationForm(profile: value),
      AsyncData() || AsyncError() when !profile.isLoading => Scaffold(
        appBar: AppHeaderBar(title: title),
        body: EmptyState(
          icon: Icons.cloud_off_outlined,
          title: ApplyStrings.loadFailed,
          message: switch (profile.error) {
            final ApiException e => e.message,
            _ => '',
          },
          action: AppButton.secondary(
            label: ApplyStrings.retry,
            expand: false,
            onPressed: () => ref.invalidate(providerProfileProvider(kind)),
          ),
        ),
      ),
      _ => Scaffold(
        appBar: AppHeaderBar(title: title),
        body: const Center(child: CircularProgressIndicator()),
      ),
    };
  }
}

class _LocationForm extends ConsumerStatefulWidget {
  const _LocationForm({required this.profile});

  final ProviderProfile profile;

  @override
  ConsumerState<_LocationForm> createState() => _LocationFormState();
}

class _LocationFormState extends ConsumerState<_LocationForm> with FormSubmitter {
  late final _form = ApplicationForm.forProfile(widget.profile);

  @override
  void dispose() {
    _form.dispose();
    super.dispose();
  }

  Future<void> _save() => submitForm(() async {
    final router = GoRouter.of(context);
    final messenger = ScaffoldMessenger.of(context);
    final address = _form.address.text.trim();
    await ref
        .read(applicationRepositoryProvider)
        .move(
          widget.profile.kind,
          pin: _form.pin!,
          city: _form.city.text.trim(),
          address: address.isEmpty ? null : address,
        );
    ref.invalidate(sellerProfileProvider); // the pickup point on the listing form
    messenger.showSnackBar(const SnackBar(content: Text(ApplyStrings.pointSaved)));
    if (router.canPop()) router.pop();
  });

  @override
  Widget build(BuildContext context) {
    final kind = widget.profile.kind;
    return Scaffold(
      appBar: AppHeaderBar(title: ApplyStrings.point(kind)),
      body: Form(
        key: formKey,
        autovalidateMode: autovalidate,
        child: ListenableBuilder(
          listenable: _form,
          builder: (context, _) => SingleChildScrollView(
            padding: const EdgeInsets.all(AppSpacing.pageGutter),
            child: FormSection(
              title: ApplyStrings.location,
              note: ApplyStrings.pointNote(kind),
              children: [
                CityFields(form: _form),
                LocationField(form: _form),
                AppTextField(
                  label: ApplyStrings.address,
                  hint: ApplyStrings.addressHint,
                  controller: _form.address,
                  textCapitalization: TextCapitalization.words,
                ),
              ],
            ),
          ),
        ),
      ),
      bottomNavigationBar: BottomActionArea(
        above: FormBanner(message: formError),
        child: Shake(
          trigger: failedAttempts,
          child: AppButton.primary(
            label: ApplyStrings.savePoint,
            loading: submitting,
            onPressed: _save,
          ),
        ),
      ),
    );
  }
}
