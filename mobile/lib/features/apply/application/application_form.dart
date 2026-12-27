import 'package:flutter/widgets.dart';

import '../../../core/location/geo_pin.dart';
import '../../../core/location/pakistan_cities.dart';
import '../../../core/widgets/media/photo_picker.dart';
import '../../account/domain/capabilities.dart';
import '../../explore/domain/common.dart';
import '../apply_strings.dart';
import '../data/application_repository.dart';
import '../domain/provider_profile.dart';

/// Where the location pin came from, for the line under the location buttons.
enum PinSource { profile, device, city }

/// The provider application while it is filled in across its four steps. Holds the text
/// controllers, so the steps can come and go without losing what was typed. Prefilled from
/// the profiles already started (drafts and applications that were not approved).
class ApplicationForm extends ChangeNotifier {
  ApplicationForm(this.seed, {ProfileKind? preselect}) {
    final profiles = seed.profiles;
    final applicable = seed.applicable;
    roles = {
      if (preselect != null && applicable.contains(preselect)) preselect,
      if (preselect == null)
        for (final k in applicable)
          if (profiles.containsKey(k)) k,
    };
    if (roles.isEmpty && applicable.length == 1) roles = {applicable.single};

    final existing = [
      for (final k in [ProfileKind.seller, ProfileKind.craftsman]) ?profiles[k],
    ];
    final withPin = existing.where((p) => p.location != null).firstOrNull;
    pin = withPin?.location;
    pinSource = pin == null ? null : PinSource.profile;
    city.text = (withPin ?? existing.firstOrNull)?.city ?? '';
    address.text = (withPin ?? existing.firstOrNull)?.address ?? '';
    province = findCity(city.text)?.province;
    final delivery = existing.firstOrNull?.delivery ?? const DeliverySettings();
    offersDelivery = delivery.offersDelivery;
    radius.text = delivery.radiusKm?.toString() ?? '';
    baseFee.text = delivery.baseFee?.toString() ?? '';
    feePerKm.text = delivery.feePerKm?.toString() ?? '';

    final seller = profiles[ProfileKind.seller];
    businessName.text = seller?.name ?? '';
    final craftsman = profiles[ProfileKind.craftsman];
    displayName.text = craftsman?.name ?? '';
    years.text = craftsman?.yearsExperience?.toString() ?? '';
    bio.text = craftsman?.bio ?? '';
    skills = {...?craftsman?.skillIds};
  }

  /// The form for one existing [profile], to change its location after approval.
  ApplicationForm.forProfile(ProviderProfile profile)
    : this(
        ApplicationSeed(
          capabilities: const Capabilities(
            isAdmin: false,
            seller: ProfileAccess(status: ProfileStatus.approved),
            craftsman: ProfileAccess(status: ProfileStatus.approved),
          ),
          profiles: {profile.kind: profile},
        ),
      );

  final ApplicationSeed seed;

  Set<ProfileKind> roles = {};
  GeoPin? pin;
  PinSource? pinSource;

  /// Only narrows the city list; the backend stores the city alone.
  String? province;
  bool offersDelivery = false;
  Set<int> skills = {};
  List<FormPhoto> workPhotos = [];

  final city = TextEditingController();
  final address = TextEditingController();
  final radius = TextEditingController();
  final baseFee = TextEditingController();
  final feePerKm = TextEditingController();
  final businessName = TextEditingController();
  final displayName = TextEditingController();
  final years = TextEditingController();
  final bio = TextEditingController();

  ApplicationRole? get role => roles.isEmpty ? null : ApplicationRole.of(roles);
  bool get forSeller => roles.contains(ProfileKind.seller);
  bool get forCraftsman => roles.contains(ProfileKind.craftsman);

  /// Approval needs a photo of previous work; one already in the portfolio counts.
  bool get needsWorkPhotos => forCraftsman && !seed.hasWorkPhotos;

  void chooseRole(ApplicationRole value) {
    roles = {...value.kinds};
    notifyListeners();
  }

  void setPin(GeoPin value, PinSource source, {String? cityName}) {
    pin = value;
    pinSource = source;
    if (cityName != null) city.text = cityName;
    notifyListeners();
  }

  /// A new province clears a city that is not in it.
  void setProvince(String value) {
    if (value == province) return;
    province = value;
    if (findCity(city.text)?.province != value) {
      city.clear();
      if (pinSource == PinSource.city) {
        pin = null;
        pinSource = null;
      }
    }
    notifyListeners();
  }

  /// A known city also fills in its province, and sets the pin at its centre unless the phone
  /// just gave a more precise one. The saved pin stays while its city does; in another city it
  /// would be wrong. A name not in the list is kept as typed, and needs the phone's position.
  void setCity(String name) {
    final known = findCity(name);
    final next = known?.name ?? name.trim();
    final moved = next != city.text.trim();
    city.text = next;
    if (known != null) province = known.province;
    if (pin == null || (moved && pinSource != PinSource.device)) {
      pin = known?.centre;
      pinSource = known == null ? null : PinSource.city;
    }
    notifyListeners();
  }

  void setDelivery(bool value) {
    offersDelivery = value;
    notifyListeners();
  }

  void toggleSkill(int id) {
    skills = skills.contains(id) ? ({...skills}..remove(id)) : {...skills, id};
    notifyListeners();
  }

  void setWorkPhotos(List<FormPhoto> photos) {
    workPhotos = photos;
    notifyListeners();
  }

  /// The craftsman name defaults to the account name.
  void defaultDisplayName(String fullName) {
    if (displayName.text.trim().isEmpty) displayName.text = fullName;
  }

  static int? _int(TextEditingController c) => int.tryParse(c.text.trim());
  static String? _text(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();

  DeliverySettings get delivery => DeliverySettings(
    offersDelivery: offersDelivery,
    radiusKm: _int(radius),
    baseFee: _int(baseFee),
    feePerKm: _int(feePerKm),
  );

  int? get yearsExperience => _int(years);

  Json _common() => {
    'location': pin?.toJson(),
    'city': _text(city),
    'address_text': _text(address),
    ...delivery.toJson(),
  };

  Json body(ProfileKind kind) => switch (kind) {
    ProfileKind.seller => {..._common(), 'business_name': businessName.text.trim()},
    ProfileKind.craftsman => {
      ..._common(),
      'display_name': displayName.text.trim(),
      'bio': _text(bio),
      'years_experience': yearsExperience,
      'skill_category_ids': skills.toList()..sort(),
      'is_available': true,
    },
  };

  // What has reached the server, so a retry after a failure does not repeat it.
  final _saved = <ProfileKind>{};
  final _submitted = <ProfileKind>{};
  int? _workProjectId;
  final _uploadedPaths = <String>{};

  /// Saves each chosen profile, adds the previous-work photos to the portfolio, then sends
  /// each profile for review.
  Future<void> submit(ApplicationRepository repository) async {
    for (final kind in roles.difference(_submitted)) {
      await repository.save(
        kind,
        body(kind),
        exists: seed.profiles.containsKey(kind) || _saved.contains(kind),
      );
      _saved.add(kind);
    }
    final picked = workPhotos.whereType<PickedPhoto>().toList();
    if (forCraftsman && picked.isNotEmpty) {
      _workProjectId ??= await repository.addWorkProject(
        title: ApplyStrings.workProjectTitle,
        categoryId: skills.isEmpty ? null : (skills.toList()..sort()).first,
      );
      for (final photo in picked) {
        if (_uploadedPaths.contains(photo.path)) continue;
        await repository.addWorkPhoto(_workProjectId!, photo.path);
        _uploadedPaths.add(photo.path);
      }
    }
    for (final kind in roles.difference(_submitted)) {
      await repository.submit(kind);
      _submitted.add(kind);
    }
  }

  @override
  void dispose() {
    for (final c in [
      city,
      address,
      radius,
      baseFee,
      feePerKm,
      businessName,
      displayName,
      years,
      bio,
    ]) {
      c.dispose();
    }
    super.dispose();
  }
}
