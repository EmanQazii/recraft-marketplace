"""Sourcing, plan search and costing unit tests (tasks 3.5, 4.1 to 4.3). Pure, no database."""

import pytest

from app.engine.fit import FitSettings
from app.engine.parts import PartRequirement
from app.engine.plan import ExtraItem, evaluate, price_extras, round_rs, verdict_for
from app.engine.search import Seller, estimate_delivery, search
from app.engine.sourcing import Candidate, NewStock, Sourcer, grade_ok, group_parts, serves

S = FitSettings(kerf_mm=3, edge_allowance_mm=10, breakage_percent=10, thickness_tolerance_mm=1)
_next_id = iter(range(1, 10_000))


def part(key="p", length=800, width=200, qty=1, thick=18, types=("plywood",), grade="C", cat="sheet-boards",
         kind="sheet", grain=False) -> PartRequirement:
    return PartRequirement(key, key.title(), cat, kind, tuple(types), thick, length, width, qty, grain, grade)


def cand(seller=1, length=1220, width=610, qty=1, price=1000, thick=18, mtype="plywood", grade="A",
         cat="sheet-boards", delivery=False) -> Candidate:
    i = next(_next_id)
    return Candidate(i, seller, f"L{i}", cat, mtype, thick, length, width, grade, qty, price, delivery)


def new(key="ply", thick=18, price=5000, mtype="plywood", cat="sheet-boards", length=2440, width=1220) -> NewStock:
    return NewStock(key, key, cat, mtype, thick, length, width, price)


def sellers(*ids, distance=None, **kw) -> dict[int, Seller]:
    return {i: Seller(i, f"Seller {i}", distance, **kw) for i in ids}


def run(parts, cands, baselines=(), sellers_map=None, **kw):
    sellers_map = sellers_map or sellers(*{c.seller_id for c in cands})
    return evaluate(parts, params={}, quantity=kw.pop("quantity", 1), candidates=cands, sellers=sellers_map,
                    baselines=baselines or [new()], extras=kw.pop("extras", ()), settings=S, **kw)


# ---------- eligibility (3.4 rules, E12, E13) ----------

def test_grade_order():
    assert grade_ok("A", "B") and grade_ok("B", "B") and not grade_ok("C", "B") and grade_ok("C", "C")


def test_serves_checks_category_type_thickness_and_grade():
    p = part(types=("plywood", "blockboard"), grade="B")
    assert serves(p, cand(mtype="blockboard", grade="B"), 1)
    assert not serves(p, cand(mtype="mdf"), 1)
    assert not serves(p, cand(grade="C"), 1)
    assert serves(p, cand(thick=19), 1) and not serves(p, cand(thick=20), 1)
    assert not serves(p, cand(cat="solid-wood"), 1)
    assert serves(part(types=()), cand(mtype="mdf"), 1)  # empty list: any type in the category


def test_parts_group_by_category_and_thickness():
    groups = group_parts([part("a"), part("b", types=("mdf",)), part("c", thick=12), part("d", cat="tiles")])
    assert [(g.key, [p.key for p in g.parts]) for g in groups] == [
        ("sheet-boards/18", ["a", "b"]), ("sheet-boards/12", ["c"]), ("tiles/18", ["d"])]


# ---------- group fitting ----------

def test_second_listing_takes_what_the_first_cannot_hold():
    a, b = cand(qty=1, price=500), cand(qty=1, price=900)
    src = Sourcer([part(qty=3, length=1000, width=250)], [a, b], [new()], S)
    g = src.groups[0]
    plan = src.fit_sequence(g, (a, b))
    assert [(s.candidate.listing_id, s.units) for s in plan.sources] == [(a.listing_id, 1), (b.listing_id, 1)]
    assert plan.uncovered == 0 and plan.stock_cost == 1400
    assert src.fit_sequence(g, (a, a)) is None  # a listing's stock is never counted twice
    assert src.fit_sequence(g, (b, a)).stock_cost == 1400  # b holds 2, a the last one


def test_low_grade_listing_cuts_only_the_parts_it_may_supply():
    c = cand(grade="C", price=100)
    src = Sourcer([part("board", grade="B"), part("batten", width=60)], [c], [new()], S)
    plan = src.fit_sequence(src.groups[0], (c,))
    assert plan.sources[0].placed == {"batten": 1}
    assert [p.part_key for n in plan.new_lines for p in n.pieces] == ["board"]


def test_new_pricing_splits_by_allowed_types_when_no_single_baseline_fits_all():
    parts = [part("ply", types=("plywood",)), part("mdf", types=("mdf",))]
    src = Sourcer(parts, [], [new("ply-new", price=5000), new("mdf-new", mtype="mdf", price=4000)], S)
    lines, unpriced = src.price_new(src.groups[0], src.pieces(src.groups[0]))
    assert sorted((n.baseline.key, n.units) for n in lines) == [("mdf-new", 1), ("ply-new", 1)] and not unpriced


def test_part_without_baseline_is_not_feasible():
    o = run([part(types=("teak",))], [], baselines=[new()])
    assert o.verdict == "not_feasible" and o.choice.unpriced == 1
    assert any("no baseline price" in r for r in o.reasons)
    assert o.savings is None  # nothing to compare against


def test_tile_breakage_is_added_once_across_two_listings():
    tile = part("tile", 100, 100, qty=10, thick=8, types=("ceramic-tile",), cat="tiles", kind="tile")
    a = cand(length=300, width=300, qty=2, price=100, thick=8, mtype="ceramic-tile", cat="tiles", grade="B")
    b = cand(length=300, width=300, qty=5, price=120, thick=8, mtype="ceramic-tile", cat="tiles", grade="B")
    src = Sourcer([tile], [a, b], [], S)
    assert len(src.pieces(src.groups[0])) == 11  # 10 + 10 %
    plan = src.fit_sequence(src.groups[0], (a, b))
    assert [s.units for s in plan.sources] == [2, 1]  # 4 per tile: 8 then 3
    assert sum(sum(s.placed.values()) for s in plan.sources) == 11 and plan.uncovered == 0


# ---------- search (E1, E2) ----------

def test_cheapest_landed_cost_wins():
    cheap, dear = cand(seller=1, price=900), cand(seller=2, price=1000)
    o = run([part()], [dear, cheap])
    assert o.listing_ids == [cheap.listing_id] and o.verdict == "feasible"


def test_delivery_counts_in_the_landed_cost():
    cheap = cand(seller=1, price=900, delivery=True)
    dear = cand(seller=2, price=1000)
    m = {1: Seller(1, "Far", 10.0, True, None, 200, 10), 2: Seller(2, "Pickup", 3.0)}
    o = run([part()], [cheap, dear], sellers_map=m)
    assert o.listing_ids == [dear.listing_id]  # 900 + 200 + 100 delivery > 1000 + pickup


def test_tie_prefers_fewer_sellers_then_nearest():
    piece = dict(length=800, width=200)
    one = cand(seller=1, length=1000, width=500, price=1000)
    half_b = cand(seller=2, length=900, width=250, price=500)
    half_c = cand(seller=3, length=900, width=250, price=500)
    o = run([part(qty=2, **piece)], [half_b, half_c, one])
    assert o.costs.material == 1000 and o.seller_count == 1 and o.listing_ids == [one.listing_id]

    near, far = cand(seller=4, price=700), cand(seller=5, price=700)
    m = {4: Seller(4, "Near", 2.0), 5: Seller(5, "Far", 9.0)}
    assert run([part()], [far, near], sellers_map=m).listing_ids == [near.listing_id]


def test_at_most_two_sellers_and_the_three_seller_note():
    parts = [part("a", thick=6), part("b", thick=12), part("c", thick=18)]
    cands = [cand(seller=i, thick=t, price=100) for i, t in ((1, 6), (2, 12), (3, 18))]
    bases = [new(f"n{t}", thick=t, price=5000) for t in (6, 12, 18)]
    o = run(parts, cands, baselines=bases)
    assert o.seller_count == 2 and o.verdict == "possible_with_extras"
    assert o.costs.material == 200 and o.costs.missing == 5000
    assert o.three_seller is not None and len(o.three_seller.seller_ids) == 3
    assert o.three_seller.landed_cost == 300
    assert any("3-seller plan" in r and "Rs 4,900 less" in r for r in o.reasons)


def test_no_three_seller_note_when_it_is_not_cheaper():
    cands = [cand(seller=i, price=100 * i) for i in (1, 2, 3)]
    o = run([part()], cands)
    assert o.three_seller is None and o.seller_count == 1


def test_two_groups_never_use_more_units_of_a_listing_than_exist():
    shared = cand(qty=1, price=100)  # 18 mm: within tolerance of both the 18 and the 19 mm part
    o = run([part("a", thick=18), part("b", thick=19)], [shared], baselines=[new(thick=18), new("n19", thick=19)])
    assert sum(s.units for s in o.choice.sources) == 1 and o.verdict == "possible_with_extras"


def test_no_candidates_prices_everything_new():
    o = run([part()], [])
    assert o.verdict == "possible_with_extras" and o.costs.missing == 5000 and o.seller_count == 0


def test_search_counts_the_plans_it_compared():
    src = Sourcer([part()], [cand(seller=1), cand(seller=2)], [new()], S)
    r = search(src, sellers(1, 2))
    assert r.plans_considered >= 3  # all new, seller 1, seller 2 (and the pair, if useful)


# ---------- delivery (O4, D6) ----------

@pytest.mark.parametrize(("seller", "deliver", "method", "fee"), [
    (Seller(1, "S", 4.26, True, 10, 200, 30), True, "seller_delivery", 200 + 128),
    (Seller(1, "S", 4.26, True, None, None, 30), True, "seller_delivery", 128),
    (Seller(1, "S", 12.0, True, 10, 200, 30), True, "pickup", 0),
    (Seller(1, "S", 4.0, True, 10, 200, 30), False, "pickup", 0),
    (Seller(1, "S", 4.0, False), True, "pickup", 0),
    (Seller(1, "S", None, True, 10, 200, 30), True, "not_estimated", 0),
])
def test_delivery_estimate(seller, deliver, method, fee):
    d = estimate_delivery(seller, deliver)
    assert (d.method, d.fee) == (method, fee)
    assert "estimate" in d.reason


# ---------- costs (4.1, 4.3) ----------

def test_extras_scale_with_quantity_and_unpriced_extras_are_flagged():
    items = [ExtraItem("Glue", 0.25, "glue", "Glue", 450), ExtraItem("Mystery", 1)]
    lines = price_extras(items, 3)
    assert [(e.quantity, e.cost) for e in lines] == [(0.75, 338), (3, None)]
    o = run([part()], [cand()], extras=items, quantity=3)
    assert o.costs.extras == 338 and any("Mystery: no baseline price" in r for r in o.reasons)


def test_quantity_multiplier_shares_boards_and_gives_cost_per_unit():
    c = cand(qty=5, price=1000, length=1220, width=610)
    o = run([part(length=500, width=250)], [c], quantity=4)
    assert o.choice.sources[0].units == 1  # 4 pieces of 500 x 250 share one sheet (E6)
    assert o.costs.per_unit == round_rs(o.costs.total / 4) == 250


def test_budget_flag_and_verdict_helpers():
    o = run([part()], [cand(price=1000)], budget=999)
    assert o.over_budget and o.verdict == "feasible"
    assert verdict_for(o.choice) == "feasible"
    assert round_rs(2.5) == 3 and round_rs(2.4) == 2
