"""Phase 2 exit checks: the full schema migrates cleanly, matches the models, and the
database itself enforces the integrity rules (DB1 to DB10)."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.db.base import Base
from app.db.session import engine
from tests.conftest import TEST_URL


def _alembic_cfg() -> Config:
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = TEST_URL
    return cfg


@pytest.fixture
def conn():
    """A connection inside a transaction that is always rolled back."""
    with engine.connect() as c:
        tx = c.begin()
        try:
            yield c
        finally:
            tx.rollback()


def _fails(conn, sql: str, params: dict | None = None) -> bool:
    sp = conn.begin_nested()
    try:
        conn.execute(text(sql), params or {})
    except IntegrityError:
        sp.rollback()
        return True
    sp.rollback()
    return False


# ---------- structure ----------

def test_every_model_table_exists():
    tables = set(inspect(engine).get_table_names())
    assert set(Base.metadata.tables) <= tables
    assert len(Base.metadata.tables) == 49


def test_postgis_enabled(conn):
    assert conn.scalar(text("SELECT extname FROM pg_extension WHERE extname = 'postgis'")) == "postgis"


def test_models_match_migrations():
    """alembic check: no difference between the models and the migrated database."""
    command.check(_alembic_cfg())


def test_updated_at_trigger_on_every_table_that_has_it(conn):
    with_column = {t.name for t in Base.metadata.sorted_tables if "updated_at" in t.c}
    triggers = set(conn.scalars(text(
        "SELECT event_object_table FROM information_schema.triggers WHERE trigger_name LIKE 'trg_%_updated_at'"
    )))
    assert with_column == triggers


def test_updated_at_trigger_fires_on_raw_sql(conn):
    conn.execute(text("UPDATE system_settings SET updated_at = '2000-01-01' WHERE key = 'noshow_limit'"))
    ts = conn.scalar(text("SELECT updated_at FROM system_settings WHERE key = 'noshow_limit'"))
    assert ts.year > 2000


def test_task_2_1_settings_seeded(conn):
    rows = dict(conn.execute(text("SELECT key, value FROM system_settings")).all())
    assert rows["savings_verified"] is False  # DB9
    assert rows["quote_validity_hours"] == 72
    assert rows["request_response_hours"] == 48
    assert rows["max_open_requests"] == 3
    assert rows["dispute_window_days"] == 3
    # 0003 seeds an empty list; 0005 fills it with the template categories (C20).
    assert rows["product_category_whitelist"] == ["shelves", "tables", "plant-stands", "trays", "frames", "storage",
                                                  "tile-crafts", "seating"]
    assert rows["noshow_limit"] == 3  # P1.1 rows from 0001 still present


def test_downgrade_and_upgrade_round_trip():
    """alembic upgrade head works on an existing database: go back to the phase 1b schema
    with data in it, then forward again."""
    cfg = _alembic_cfg()
    command.downgrade(cfg, "0002")
    e = create_engine(TEST_URL)
    with e.begin() as c:
        assert "listings" not in inspect(c).get_table_names()
        assert "savings_verified" not in set(c.scalars(text("SELECT key FROM system_settings")))
    command.upgrade(cfg, "head")
    with e.begin() as c:
        assert "listings" in inspect(c).get_table_names()
    e.dispose()


# ---------- seed helpers for constraint tests ----------

def _user(conn, email: str) -> int:
    return conn.scalar(text(
        "INSERT INTO users (email, password_hash, full_name, phone) VALUES (:e, 'x', 'T', '03001234567') RETURNING id"
    ), {"e": email})


def _seller(conn, user_id: int) -> int:
    return conn.scalar(text(
        "INSERT INTO seller_profiles (user_id, business_name, status, location) "
        "VALUES (:u, 'S', 'approved', 'SRID=4326;POINT(71.52 30.15)') RETURNING id"
    ), {"u": user_id})


def _listing(conn, seller_id: int, title: str = "Plywood offcut", description: str = "18mm ply") -> int:
    cat = conn.scalar(text(
        "INSERT INTO material_categories (slug, name, kind) VALUES ('sheet-' || gen_random_uuid(), 'Sheet', 'sheet') "
        "RETURNING id"
    ))
    mt = conn.scalar(text(
        "INSERT INTO material_types (category_id, slug, name, density_kg_m3) "
        "VALUES (:c, 'ply-' || gen_random_uuid(), 'Plywood', 600) RETURNING id"
    ), {"c": cat})
    return conn.scalar(text(
        "INSERT INTO listings (seller_id, material_type_id, title, description, length_mm, width_mm, thickness_mm, "
        "quantity, grade, price, status, location) VALUES (:s, :m, :t, :d, 1200, 600, 18, 2, 'B', 1100, 'active', "
        "'SRID=4326;POINT(71.52 30.15)') RETURNING id"
    ), {"s": seller_id, "m": mt, "t": title, "d": description})


# ---------- integrity by constraint ----------

def test_listing_checks(conn):
    s = _seller(conn, _user(conn, "ls@x.com"))
    lid = _listing(conn, s)
    assert _fails(conn, "UPDATE listings SET status = 'bogus' WHERE id = :i", {"i": lid})
    assert _fails(conn, "UPDATE listings SET quantity = -1 WHERE id = :i", {"i": lid})
    assert _fails(conn, "UPDATE listings SET grade = 'D' WHERE id = :i", {"i": lid})
    assert _fails(conn, "UPDATE listings SET thickness_mm = 0 WHERE id = :i", {"i": lid})


def test_profile_one_per_user_and_status_check(conn):
    u = _user(conn, "p@x.com")
    _seller(conn, u)
    assert _fails(conn, "INSERT INTO seller_profiles (user_id, business_name) VALUES (:u, 'Again')", {"u": u})
    assert _fails(conn, "UPDATE seller_profiles SET status = 'vip' WHERE user_id = :u", {"u": u})


def test_images_need_exactly_one_owner_and_one_primary(conn):
    lid = _listing(conn, _seller(conn, _user(conn, "img@x.com")))
    ins = ("INSERT INTO images (listing_id, product_id, storage_key, thumb_key, content_type, size_bytes, width, "
           "height, is_primary) VALUES (:l, NULL, :k, :k, 'image/jpeg', 10, 10, 10, :p)")
    conn.execute(text(ins), {"l": lid, "k": "a.jpg", "p": True})
    assert _fails(conn, ins, {"l": lid, "k": "b.jpg", "p": True})  # second primary rejected
    conn.execute(text(ins), {"l": lid, "k": "c.jpg", "p": False})
    assert _fails(conn, ins.replace(":l, NULL", "NULL, NULL"), {"l": None, "k": "d.jpg", "p": False})  # no owner


def test_order_provider_must_match_type_and_pickup_is_free(conn):
    buyer = _user(conn, "buyer@x.com")
    seller = _seller(conn, _user(conn, "sel@x.com"))
    base = ("INSERT INTO orders (order_type, buyer_id, payer_id, seller_id, craftsman_id, delivery_method, "
            "delivery_fee, items_total, total) VALUES (:t, :b, :b, :s, NULL, :m, :f, 1000, :tot)")
    conn.execute(text(base), {"t": "material", "b": buyer, "s": seller, "m": "pickup", "f": 0, "tot": 1000})
    assert _fails(conn, base, {"t": "product", "b": buyer, "s": seller, "m": "pickup", "f": 0, "tot": 1000})
    assert _fails(conn, base, {"t": "material", "b": buyer, "s": seller, "m": "pickup", "f": 200, "tot": 1200})
    assert _fails(conn, base, {"t": "material", "b": buyer, "s": seller, "m": "seller_delivery", "f": 200,
                               "tot": 999})  # total must equal items + fee


def test_disputes_exactly_one_subject_and_one_open(conn):
    buyer = _user(conn, "d@x.com")
    seller = _seller(conn, _user(conn, "ds@x.com"))
    oid = conn.scalar(text(
        "INSERT INTO orders (order_type, buyer_id, payer_id, seller_id, delivery_method, items_total, total) "
        "VALUES ('material', :b, :b, :s, 'pickup', 100, 100) RETURNING id"
    ), {"b": buyer, "s": seller})
    ins = "INSERT INTO disputes (order_id, job_id, raised_by, reason) VALUES (:o, NULL, :b, 'late')"
    conn.execute(text(ins), {"o": oid, "b": buyer})
    assert _fails(conn, ins, {"o": oid, "b": buyer})  # one open dispute per order
    assert _fails(conn, "INSERT INTO disputes (order_id, job_id, raised_by, reason) VALUES (NULL, NULL, :b, 'x')",
                  {"b": buyer})
    assert _fails(conn, "UPDATE disputes SET status = 'resolved' WHERE order_id = :o", {"o": oid})  # needs outcome


def test_status_history_rejects_unknown_status(conn):
    buyer = _user(conn, "h@x.com")
    seller = _seller(conn, _user(conn, "hs@x.com"))
    oid = conn.scalar(text(
        "INSERT INTO orders (order_type, buyer_id, payer_id, seller_id, delivery_method, items_total, total) "
        "VALUES ('material', :b, :b, :s, 'pickup', 100, 100) RETURNING id"
    ), {"b": buyer, "s": seller})
    ok = "INSERT INTO order_status_history (order_id, to_status, actor_type) VALUES (:o, :st, 'buyer')"
    conn.execute(text(ok), {"o": oid, "st": "placed"})
    assert _fails(conn, ok, {"o": oid, "st": "teleported"})


# ---------- search and location ----------

def test_listing_full_text_search_uses_gin_index(conn):
    s = _seller(conn, _user(conn, "fts@x.com"))
    lid = _listing(conn, s, title="Sheesham table top", description="Solid hardwood, light marks")
    _listing(conn, s, title="Blockboard sheet", description="Unused")
    found = conn.scalars(text(
        "SELECT id FROM listings WHERE search_vector @@ websearch_to_tsquery('english', 'hardwood')"
    )).all()
    assert found == [lid]
    conn.execute(text("SET LOCAL enable_seqscan = off"))
    plan = "\n".join(conn.scalars(text(
        "EXPLAIN SELECT id FROM listings WHERE search_vector @@ websearch_to_tsquery('english', 'hardwood')"
    )))
    assert "ix_listings_search_vector" in plan


def test_search_vector_updates_on_edit(conn):
    lid = _listing(conn, _seller(conn, _user(conn, "fts2@x.com")), title="Old title", description="")
    conn.execute(text("UPDATE listings SET title = 'Deodar beam' WHERE id = :i"), {"i": lid})
    assert conn.scalar(text(
        "SELECT count(*) FROM listings WHERE id = :i AND search_vector @@ to_tsquery('english', 'deodar')"
    ), {"i": lid}) == 1


def test_radius_query_with_st_dwithin(conn):
    lid = _listing(conn, _seller(conn, _user(conn, "geo@x.com")))  # at Multan
    near = conn.scalar(text(
        "SELECT count(*) FROM listings WHERE id = :i AND "
        "ST_DWithin(location, 'SRID=4326;POINT(71.47 30.20)'::geography, 10000)"
    ), {"i": lid})
    far = conn.scalar(text(
        "SELECT count(*) FROM listings WHERE id = :i AND "
        "ST_DWithin(location, 'SRID=4326;POINT(74.35 31.52)'::geography, 10000)"  # Lahore
    ), {"i": lid})
    assert (near, far) == (1, 0)
