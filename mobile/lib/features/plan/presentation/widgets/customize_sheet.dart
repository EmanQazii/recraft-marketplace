import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/buttons/app_button.dart';
import '../../../../core/widgets/inputs/quantity_stepper.dart';
import '../../domain/project.dart';
import '../../plan_strings.dart';

/// The sizes and quantity chosen in the sheet.
typedef SizeChoice = ({Map<String, int> params, int quantity});

/// "Customize": a slider for every size the project allows, snapping to its steps, and how
/// many to make. Completes with the choice, or null when dismissed.
Future<SizeChoice?> showCustomizeSheet(
  BuildContext context, {
  required ProjectDetail project,
  required Map<String, int> params,
  required int quantity,
}) => showModalBottomSheet<SizeChoice>(
  context: context,
  useRootNavigator: true,
  isScrollControlled: true,
  builder: (_) => _CustomizeSheet(project: project, params: params, quantity: quantity),
);

class _CustomizeSheet extends StatefulWidget {
  const _CustomizeSheet({required this.project, required this.params, required this.quantity});

  final ProjectDetail project;
  final Map<String, int> params;
  final int quantity;

  @override
  State<_CustomizeSheet> createState() => _CustomizeSheetState();
}

class _CustomizeSheetState extends State<_CustomizeSheet> {
  late final Map<String, int> _params = {...widget.project.defaults, ...widget.params};
  late int _quantity = widget.quantity;

  bool get _isDefault =>
      _quantity == 1 && widget.project.parameters.every((p) => _params[p.key] == p.defaultValue);

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(AppSpacing.lg, 0, AppSpacing.lg, AppSpacing.md),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    PlanStrings.customizeTitle,
                    style: type.headline.copyWith(fontSize: 24, color: palette.textStrong),
                  ),
                ),
                TextButton(
                  onPressed: _isDefault
                      ? null
                      : () => setState(() {
                          _params.addAll(widget.project.defaults);
                          _quantity = 1;
                        }),
                  style: TextButton.styleFrom(foregroundColor: palette.accent),
                  child: const Text(PlanStrings.reset),
                ),
              ],
            ),
            Text(
              PlanStrings.customizeBody,
              style: type.bodySmall.copyWith(color: palette.textSubtle),
            ),
            const SizedBox(height: AppSpacing.sm),
            for (final p in widget.project.parameters) _slider(p),
            const SizedBox(height: AppSpacing.xs),
            Row(
              children: [
                Expanded(
                  child: Text(
                    PlanStrings.quantity,
                    style: type.label.copyWith(fontSize: 15, color: palette.textStrong),
                  ),
                ),
                QuantityStepper(
                  value: _quantity,
                  max: 20,
                  onChanged: (q) => setState(() => _quantity = q),
                ),
              ],
            ),
            const SizedBox(height: AppSpacing.lg),
            AppButton.primary(
              label: PlanStrings.apply,
              onPressed: () => Navigator.pop<SizeChoice>(context, (
                params: {for (final p in widget.project.parameters) p.key: _params[p.key]!},
                quantity: _quantity,
              )),
            ),
          ],
        ),
      ),
    );
  }

  Widget _slider(SizeParameter p) {
    final palette = context.palette;
    final type = context.type;
    final value = _params[p.key] ?? p.defaultValue;
    final divisions = ((p.max - p.min) / p.step).round();
    final cm = PlanStrings.sizes({p.key: value});
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.xs),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(p.label, style: type.label.copyWith(color: palette.textStrong)),
              ),
              Text(
                cm,
                style: type.label.copyWith(fontWeight: FontWeight.w700, color: palette.primary),
              ),
            ],
          ),
          SliderTheme(
            data: SliderTheme.of(context).copyWith(
              activeTrackColor: palette.primary,
              inactiveTrackColor: palette.line,
              thumbColor: palette.accent,
              overlayColor: palette.accent.withValues(alpha: 0.12),
              tickMarkShape: SliderTickMarkShape.noTickMark,
              thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 10, elevation: 0),
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 14),
              valueIndicatorColor: palette.textStrong,
              valueIndicatorTextStyle: type.micro.copyWith(color: palette.field),
              trackHeight: 4,
            ),
            child: Slider(
              value: value.toDouble(),
              min: p.min.toDouble(),
              max: p.max.toDouble(),
              divisions: divisions > 0 ? divisions : null,
              label: cm,
              semanticFormatterCallback: (_) => '${p.label} $cm',
              onChanged: (v) {
                final snapped = p.snap(v);
                if (snapped == value) return;
                HapticFeedback.selectionClick();
                setState(() => _params[p.key] = snapped);
              },
            ),
          ),
          Row(
            children: [
              Text(
                PlanStrings.sizes({p.key: p.min}),
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
              const Spacer(),
              Text(
                PlanStrings.sizes({p.key: p.max}),
                style: type.micro.copyWith(color: palette.textSubtle),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
