"""Project ranking (task 4.5, E11). Pure functions, no database access.

Verdict order comes first: feasible, then possible_with_extras, then not_feasible. Within a
verdict the score is a weighted sum of four parts, each between 0 and 1:

  savings       savings percentage of the new-equivalent cost (only once savings_verified)
  preference    how well the template matches the buyer's onboarding preferences
  availability  share of the pieces that listings cover
  distance      how close the farthest seller is, inside the radius setting

The weights come from system_settings (rank_w_*), never from constants. A part that cannot
be worked out (no pin, no preferences, savings not verified) counts as 0, and the weights are
not re-spread, so missing information never lifts a template above one that has it.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.engine.plan import VERDICT_ORDER

COMPONENTS = ("savings", "preference", "availability", "distance")

# Difficulty fit per skill level (beginner should see easy projects first).
SKILL_FIT = {
    "beginner": {"easy": 1.0, "medium": 0.5, "hard": 0.0},
    "intermediate": {"easy": 1.0, "medium": 1.0, "hard": 0.5},
    "advanced": {"easy": 1.0, "medium": 1.0, "hard": 1.0},
}


@dataclass(frozen=True)
class RankWeights:
    savings: int
    preference: int
    availability: int
    distance: int

    @classmethod
    def from_settings(cls, values: Mapping[str, object]) -> "RankWeights":
        return cls(*(int(values[f"rank_w_{c}"]) for c in COMPONENTS))  # type: ignore[arg-type]

    @property
    def total(self) -> int:
        return self.savings + self.preference + self.availability + self.distance


@dataclass(frozen=True)
class Preferences:
    categories: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()  # spaces, styles and colours together
    budget_min: int | None = None
    budget_max: int | None = None
    skill_level: str | None = None

    @property
    def is_empty(self) -> bool:
        return not (self.categories or self.tags or self.skill_level
                    or self.budget_min is not None or self.budget_max is not None)


@dataclass(frozen=True)
class TemplateFacts:
    category: str  # template category slug
    difficulty: str
    tags: tuple[str, ...] = ()


def budget_fit(total: int, budget_min: int | None, budget_max: int | None) -> float:
    """1 inside the budget (cheaper than the minimum is still fine); falls to 0 at twice the
    maximum."""
    if budget_max is None or total <= budget_max:
        return 1.0
    if budget_max == 0:
        return 0.0
    return max(0.0, 1.0 - (total - budget_max) / budget_max)


def preference_fit(prefs: Preferences, facts: TemplateFacts, total: int) -> float | None:
    """Mean of the parts the buyer has set; None when no preference is set at all."""
    parts: list[float] = []
    if prefs.categories:
        parts.append(1.0 if facts.category in prefs.categories else 0.0)
    if prefs.tags:
        parts.append(1.0 if set(prefs.tags) & set(facts.tags) else 0.0)
    if prefs.budget_min is not None or prefs.budget_max is not None:
        parts.append(budget_fit(total, prefs.budget_min, prefs.budget_max))
    if prefs.skill_level in SKILL_FIT:
        parts.append(SKILL_FIT[prefs.skill_level].get(facts.difficulty, 0.0))
    return sum(parts) / len(parts) if parts else None


def availability(covered: int, uncovered: int) -> float:
    """Share of pieces cut from listings rather than bought new."""
    total = covered + uncovered
    return covered / total if total else 0.0


def distance_fit(distances_km: Sequence[float | None], radius_km: float) -> float | None:
    """1 at the buyer's pin, 0 at or beyond the radius, judged by the farthest seller. None
    when there is no pin or no seller (everything bought new)."""
    known = [d for d in distances_km if d is not None]
    if not known or len(known) != len(distances_km) or radius_km <= 0:
        return None
    return max(0.0, 1.0 - max(known) / radius_km)


def savings_fit(savings_pct: float | None) -> float | None:
    if savings_pct is None:
        return None
    return min(1.0, max(0.0, savings_pct / 100))


@dataclass(frozen=True)
class RankScore:
    verdict: str
    savings: float | None
    preference: float | None
    availability: float | None
    distance: float | None
    score: float  # 0 to 100

    def sort_key(self, title: str = "", template_id: int = 0) -> tuple:
        return (VERDICT_ORDER.index(self.verdict), -round(self.score, 6), title, template_id)


def score(verdict: str, weights: RankWeights, *, savings: float | None = None, preference: float | None = None,
          availability: float | None = None, distance: float | None = None) -> RankScore:
    parts = {"savings": savings, "preference": preference, "availability": availability, "distance": distance}
    total = weights.total
    value = 0.0
    if total > 0:
        value = 100 * sum(getattr(weights, k) * (v or 0.0) for k, v in parts.items()) / total
    return RankScore(verdict, savings, preference, availability, distance, round(value, 2))


def rank(items: Sequence[tuple[RankScore, str, int]]) -> list[int]:
    """Template ids in ranked order; items are (score, title, template id)."""
    return [tid for s, title, tid in sorted(items, key=lambda x: x[0].sort_key(x[1], x[2]))]
