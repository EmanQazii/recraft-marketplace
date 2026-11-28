"""Projects ranked for one buyer (task 4.5, E11).

Every published template is planned at its default sizes and quantity 1, to the buyer's pin,
without the buyer's own listings (C17). Then verdict order first and the E11 score within a
verdict, with the weights read from system_settings.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.geo import Pin
from app.engine.plan import PlanOutcome
from app.engine.ranking import (
    Preferences,
    RankScore,
    RankWeights,
    TemplateFacts,
    availability,
    distance_fit,
    preference_fit,
    savings_fit,
    score,
)
from app.models import BuyerPreferences, Template, User
from app.schemas.plans import DestinationOut
from app.schemas.ranking import ForMeParams
from app.services.planner import compute_plan, savings_visible
from app.services.plans import saved_pin
from app.services.settings import all_settings
from app.services.templates import published_cards


def preferences_of(db: Session, user: User) -> Preferences:
    row = db.get(BuyerPreferences, user.id)
    if row is None:
        return Preferences()
    return Preferences(categories=tuple(row.categories), tags=(*row.spaces, *row.styles, *row.colours),
                       budget_min=row.budget_min, budget_max=row.budget_max, skill_level=row.skill_level)


def coverage(outcome: PlanOutcome) -> tuple[int, int]:
    """(pieces cut from listings, pieces bought new or unpriced)."""
    if outcome.choice is None:
        return 0, 0
    covered = sum(sum(s.placed.values()) for s in outcome.choice.sources)
    return covered, outcome.choice.uncovered


def score_plan(outcome: PlanOutcome, facts: TemplateFacts, prefs: Preferences, weights: RankWeights,
               radius_km: float, show_savings: bool) -> tuple[RankScore, list[str]]:
    covered, uncovered = coverage(outcome)
    distances = [d.distance_km for d in outcome.choice.deliveries] if outcome.choice else []
    pref = preference_fit(prefs, facts, outcome.costs.total)
    dist = distance_fit(distances, radius_km)
    sav = savings_fit(outcome.savings.savings_pct) if show_savings and outcome.savings else None
    avail = availability(covered, uncovered)
    s = score(outcome.verdict, weights, savings=sav, preference=pref, availability=avail, distance=dist)

    reasons: list[str] = []
    if pref is None:
        reasons.append("No preferences saved, so preference fit counts as 0.")
    else:
        if prefs.categories and facts.category in prefs.categories:
            reasons.append("In a category you chose.")
        if outcome.over_budget:
            reasons.append("Over your budget.")
    total = covered + uncovered
    reasons.append(f"{covered} of {total} pieces from listings." if total else "No pieces to cut.")
    if dist is not None:
        reasons.append(f"Farthest seller about {round(max(d for d in distances if d is not None), 1)} km away "
                       "(straight-line estimate).")
    elif not distances:
        reasons.append("No listing used, so distance counts as 0.")
    else:
        reasons.append("No location pin, so distance counts as 0.")
    return s, reasons


def for_me(db: Session, user: User, p: ForMeParams) -> dict[str, Any]:
    if p.lat is not None and p.lng is not None:
        pin: Pin | None = Pin(lat=p.lat, lng=p.lng)
        dest = DestinationOut(kind="request", pin=pin)
    else:
        pin = saved_pin(db, user)
        dest = DestinationOut(kind="saved_pin", pin=pin) if pin else DestinationOut(kind="none")

    values = all_settings(db)
    weights = RankWeights.from_settings(values)
    radius = float(values["what_can_i_build_radius_km"])
    show_savings = savings_visible(db)
    prefs = preferences_of(db, user)

    cards = [c for c in published_cards(db) if not p.category or c["category"]["slug"] in p.category]
    templates = {t.id: t for t in db.scalars(select(Template).where(Template.id.in_([c["id"] for c in cards])))}
    ranked: list[tuple[tuple, dict[str, Any]]] = []
    for card in cards:
        t = templates[card["id"]]
        outcome = compute_plan(db, t, None, 1, destination=pin, budget=prefs.budget_max, user_id=user.id)
        facts = TemplateFacts(card["category"]["slug"], t.difficulty, tuple(t.tags))
        s, reasons = score_plan(outcome, facts, prefs, weights, radius, show_savings)
        item = dict(**card, verdict=outcome.verdict, over_budget=outcome.over_budget,
                    total_cost=outcome.costs.total, seller_count=outcome.seller_count,
                    rank=dict(score=s.score, preference=s.preference, availability=s.availability or 0.0,
                              distance=s.distance),
                    rank_reasons=reasons)
        ranked.append((s.sort_key(t.title, t.id), item))
    ranked.sort(key=lambda x: x[0])
    items = [item for _, item in ranked]
    return dict(items=items[p.offset:p.offset + p.limit], total=len(items), limit=p.limit, offset=p.offset,
                destination=dest, weights=dict(savings=weights.savings, preference=weights.preference,
                                               availability=weights.availability, distance=weights.distance))
