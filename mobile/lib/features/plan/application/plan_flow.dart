import 'package:flutter/foundation.dart' show immutable;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../explore/domain/craftsman.dart';
import '../data/plan_repository.dart';
import '../domain/plan_result.dart';
import '../domain/project.dart';

/// The most craftsmen one request can go to (backend C13).
const maxCraftsmen = 3;

/// The project being planned, from its detail page to the quote request: the sizes, the
/// saved plan once there is one, and the craftsmen chosen to quote.
@immutable
class PlanFlowState {
  const PlanFlowState({
    required this.project,
    required this.spec,
    this.saved,
    this.craftsmen = const [],
  });

  final ProjectDetail project;
  final PlanSpec spec;

  /// The saved plan, when it matches [spec].
  final SavedPlan? saved;
  final List<Craftsman> craftsmen;

  PlanFlowState copyWith({
    PlanSpec? spec,
    SavedPlan? saved,
    bool clearSaved = false,
    List<Craftsman>? craftsmen,
  }) => PlanFlowState(
    project: project,
    spec: spec ?? this.spec,
    saved: clearSaved ? null : saved ?? this.saved,
    craftsmen: craftsmen ?? this.craftsmen,
  );
}

final planFlowProvider = NotifierProvider<PlanFlow, PlanFlowState?>(PlanFlow.new);

class PlanFlow extends Notifier<PlanFlowState?> {
  @override
  PlanFlowState? build() => null;

  PlanFlowState get _state => state ?? (throw StateError('No project is being planned'));

  /// Starts planning [project] at its default sizes, unless it is already being planned.
  void start(ProjectDetail project) {
    if (state?.project.slug == project.slug) return;
    state = PlanFlowState(
      project: project,
      spec: PlanSpec(slug: project.slug, params: project.defaults),
    );
  }

  /// Picks up a saved plan from "My Projects".
  void resume(ProjectDetail project, SavedPlan saved) =>
      state = PlanFlowState(project: project, spec: saved.plan.spec, saved: saved);

  void setSizes(Map<String, int> params, {int? quantity}) {
    final spec = _state.spec.copyWith(params: params, quantity: quantity);
    if (spec == _state.spec) return;
    state = _state.copyWith(spec: spec, clearSaved: true);
  }

  /// The saved plan for the current sizes, saving it first if needed.
  Future<SavedPlan> ensureSaved() async {
    final current = _state;
    final saved = current.saved;
    if (saved != null && saved.plan.spec == current.spec) return saved;
    final fresh = await ref.read(planRepositoryProvider).save(current.spec);
    if (ref.mounted && state?.spec == current.spec) state = _state.copyWith(saved: fresh);
    return fresh;
  }

  bool isChosen(Craftsman c) => _state.craftsmen.any((x) => x.id == c.id);

  /// Adds or removes [c]. Returns false when three are already chosen.
  bool toggleCraftsman(Craftsman c) {
    final chosen = _state.craftsmen;
    if (isChosen(c)) {
      state = _state.copyWith(
        craftsmen: [
          for (final x in chosen)
            if (x.id != c.id) x,
        ],
      );
      return true;
    }
    if (chosen.length >= maxCraftsmen) return false;
    state = _state.copyWith(craftsmen: [...chosen, c]);
    return true;
  }

  /// Done: the request was sent.
  void finish() => state = null;
}
