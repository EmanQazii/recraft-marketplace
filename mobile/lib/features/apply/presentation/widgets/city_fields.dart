import 'package:flutter/material.dart';

import '../../../../core/location/pakistan_cities.dart';
import '../../../../core/widgets/feedback/option_sheet.dart';
import '../../../../core/widgets/feedback/search_picker_sheet.dart';
import '../../../../core/widgets/forms/select_field.dart';
import '../../application/application_form.dart';
import '../../apply_strings.dart';

/// Province, then a searchable City picker. The city list follows the province; a search
/// also finds cities in other provinces, and a town that is not listed can be typed in.
class CityFields extends StatelessWidget {
  const CityFields({super.key, required this.form});

  final ApplicationForm form;

  Future<void> _chooseProvince(BuildContext context) async {
    final value = await showOptionSheet<String>(
      context,
      title: ApplyStrings.province,
      options: [
        for (final p in pakistanProvinces.keys)
          SheetOption(
            value: p,
            label: p,
            detail: ApplyStrings.cityCount(pakistanProvinces[p]!.length),
            selected: p == form.province,
          ),
      ],
    );
    if (value != null) form.setProvince(value);
  }

  Future<void> _chooseCity(BuildContext context) async {
    final province = form.province;
    final own = province == null ? allCities : pakistanProvinces[province]!;
    PickerItem<String> item(KnownCity c) =>
        PickerItem(value: c.name, label: c.name, detail: province == null ? c.province : null);
    final value = await showSearchPicker<String>(
      context,
      title: province == null ? ApplyStrings.city : ApplyStrings.cityIn(province),
      searchHint: ApplyStrings.searchCity,
      items: [for (final c in own) item(c)],
      searchExtra: [
        for (final c in allCities)
          if (c.province != province) PickerItem(value: c.name, label: c.name, detail: c.province),
      ],
      selectedLabel: form.city.text.trim(),
      emptyMessage: ApplyStrings.noCity,
      onCustom: (q) => q,
      customLabel: ApplyStrings.useTypedCity,
    );
    if (value != null) form.setCity(value);
  }

  @override
  Widget build(BuildContext context) {
    final city = form.city.text.trim();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SelectField(
          label: ApplyStrings.province,
          hint: ApplyStrings.provinceHint,
          value: form.province,
          onTap: () => _chooseProvince(context),
        ),
        const SizedBox(height: 14),
        SelectField(
          label: ApplyStrings.city,
          hint: form.province == null ? ApplyStrings.cityHintAny : ApplyStrings.cityHint,
          value: city.isEmpty ? null : city,
          requiredMessage: ApplyStrings.cityRequired,
          onTap: () => _chooseCity(context),
        ),
      ],
    );
  }
}
