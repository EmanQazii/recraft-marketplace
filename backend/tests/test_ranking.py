"""E11 ranking unit tests (task 4.5): both weight configurations, verdict order first,
and each score part. Pure, no database."""

import pytest

from app.engine.ranking import (
    Preferences,
    RankWeights,
    TemplateFacts,
    availability,
    budget_fit,
    distance_fit,
    preference_fit,
    rank,
    savings_fit,
    score,
)

BEFORE = RankWeights.from_settings(
    {"rank_w_savings": 0, "rank_w_preference": 40, "rank_w_availability": 35, "rank_w_distance": 25})
AFTER = RankWeights.from_settings(
    {"rank_w_savings": 40, "rank_w_preference": 25, "rank_w_availability": 20, "rank_w_distance": 15})

# A saves a lot but fits the buyer poorly; B fits well but saves little.
A = dict(savings=0.9, preference=0.2, availability=0.5, distance=0.5)
B = dict(savings=0.1, preference=0.8, availability=0.6, distance=0.6)


def test_weights_come_from_the_settings_values():
    assert (BEFORE.savings, BEFORE.preference, BEFORE.availability, BEFORE.distance) == (0, 40, 35, 25)
    assert BEFORE.total == AFTER.total == 100


def test_before_validation_savings_do_not_count():
    a, b = score("feasible", BEFORE, **A), score("feasible", BEFORE, **B)
    assert a.score == pytest.approx(0 + 8 + 17.5 + 12.5)
    assert b.score == pytest.approx(0 + 32 + 21 + 15)
    assert rank([(a, "A", 1), (b, "B", 2)]) == [2, 1]
    assert score("feasible", BEFORE, **{**A, "savings": 0.0}).score == a.score  # savings weight 0


def test_after_validation_savings_lead():
    a, b = score("feasible", AFTER, **A), score("feasible", AFTER, **B)
    assert a.score == pytest.approx(36 + 5 + 10 + 7.5)
    assert b.score == pytest.approx(4 + 20 + 12 + 9)
    assert rank([(a, "A", 1), (b, "B", 2)]) == [1, 2]


@pytest.mark.parametrize("weights", [BEFORE, AFTER])
def test_verdict_order_comes_before_the_score(weights):
    best = dict(savings=1, preference=1, availability=1, distance=1)
    worst = dict(savings=0, preference=0, availability=0, distance=0)
    items = [(score("not_feasible", weights, **best), "N", 1),
             (score("possible_with_extras", weights, **best), "P", 2),
             (score("feasible", weights, **worst), "F", 3)]
    assert rank(items) == [3, 2, 1]


def test_ties_go_to_title_then_id():
    s = score("feasible", BEFORE, availability=0.5)
    assert rank([(s, "Shelf", 9), (s, "Box", 4), (s, "Box", 2)]) == [2, 4, 9]


def test_missing_parts_count_as_zero_and_weights_are_not_spread():
    full = score("feasible", BEFORE, preference=1, availability=1, distance=1)
    no_pin = score("feasible", BEFORE, preference=1, availability=1, distance=None)
    assert full.score == 100 and no_pin.score == 75


def test_zero_weights_score_zero():
    assert score("feasible", RankWeights(0, 0, 0, 0), availability=1).score == 0


# ---------- the parts ----------

def test_preference_fit_averages_the_parts_the_buyer_set():
    facts = TemplateFacts("shelves", "easy", ("bedroom", "minimal"))
    assert preference_fit(Preferences(), facts, 1000) is None
    assert preference_fit(Preferences(categories=("shelves",)), facts, 1000) == 1
    assert preference_fit(Preferences(categories=("tables",)), facts, 1000) == 0
    assert preference_fit(Preferences(tags=("minimal",)), facts, 1000) == 1
    p = Preferences(categories=("shelves",), skill_level="beginner", budget_max=1000)
    assert preference_fit(p, TemplateFacts("shelves", "medium"), 1500) == pytest.approx((1 + 0.5 + 0.5) / 3)
    assert preference_fit(Preferences(skill_level="advanced"), TemplateFacts("x", "hard"), 1) == 1


def test_budget_fit():
    assert budget_fit(900, None, 1000) == 1 and budget_fit(100, 500, 1000) == 1
    assert budget_fit(1500, None, 1000) == 0.5 and budget_fit(5000, None, 1000) == 0
    assert budget_fit(10, None, 0) == 0


def test_availability_and_distance_and_savings():
    assert availability(3, 1) == 0.75 and availability(0, 0) == 0
    assert distance_fit([5.0, 10.0], 25) == pytest.approx(0.6)  # the farthest seller counts
    assert distance_fit([40.0], 25) == 0
    assert distance_fit([], 25) is None and distance_fit([None], 25) is None
    assert savings_fit(None) is None and savings_fit(35) == 0.35 and savings_fit(-5) == 0 and savings_fit(150) == 1
