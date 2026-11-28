import pytest

from app.core.errors import AppError
from app.services.settings import all_settings, get_setting

EXPECTED = {
    "thickness_tolerance_mm": 1,
    "max_open_orders_per_buyer": 3,
    "noshow_limit": 3,
    "rank_w_savings": 0,
    "rank_w_preference": 40,
    "rank_w_availability": 35,
    "rank_w_distance": 25,
    "edge_allowance_mm": 10,
    "default_kerf_mm": 3,
    "tile_breakage_allowance_percent": 10,
    "fee_revision_hold_hours": 12,
    "order_expiry_placed_hours": 24,
    "order_expiry_confirmed_hours": 48,
    "order_expiry_ready_hours": 48,
}


def test_p1_1_settings_seeded(db):
    settings = all_settings(db)
    for key, value in EXPECTED.items():
        assert settings[key] == value, key


def test_ranking_weights_sum_to_100(db):
    keys = ["rank_w_savings", "rank_w_preference", "rank_w_availability", "rank_w_distance"]
    assert sum(get_setting(db, k) for k in keys) == 100


def test_missing_setting_raises(db):
    with pytest.raises(AppError) as exc:
        get_setting(db, "no_such_key")
    assert exc.value.code.code == "SETTING_NOT_FOUND"
