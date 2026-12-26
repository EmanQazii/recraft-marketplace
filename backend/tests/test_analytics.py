"""Admin analytics reports and downloads.

The test database is shared by every test, so each test moves its own rows to a month in 2019,
before any other test's data (so they sort last in every queue), and asks for that month only.
"""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select, update

from app.models import Dispute, Job, Order, Quote
from app.services.analytics import make_period
from tests.actors import make_actor
from tests.helpers import API
from tests.test_disputes import dispute, resolve
from tests.test_order_flow import act, admin, placed, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen  # noqa: F401 (fixture)
from tests.test_reviews import completed_job

ANALYTICS = f"{API}/admin/analytics"


def ok(r, status=200):
    assert r.status_code == status, r.text
    return r.json()


def report(client, admin_, key, start, end, status=200):  # noqa: F811
    r = client.get(f"{ANALYTICS}/{key}", headers=admin_.headers,
                   params={"start": start.isoformat(), "end": end.isoformat()})
    return ok(r, status)


def metric(rep, key):
    [m] = [m for m in rep["metrics"] if m["key"] == key]
    return m["value"], m["previous"]


def table(rep, key):
    [t] = [t for t in rep["tables"] if t["key"] == key]
    return t["rows"]


def move_order(db, oid, created: datetime, completed: datetime | None = None, **values):
    db.execute(update(Order).where(Order.id == oid).values(created_at=created, completed_at=completed, **values))
    db.commit()


def completed_order(client, placed_, **over):  # noqa: F811
    seller, buyer, listing, o = placed_(**over)
    for step in ("confirm", "ready", "complete"):
        ok(act(client, seller, o["id"], step))
    return seller, buyer, o


# ---------- access and period ----------

def test_only_admins_see_analytics(client, db, admin):  # noqa: F811
    buyer = make_actor(client, db, "buyer")
    assert client.get(ANALYTICS, headers=buyer.headers).status_code == 403
    assert client.get(f"{ANALYTICS}/orders/export", headers=buyer.headers).status_code == 403
    keys = [r["key"] for r in ok(client.get(ANALYTICS, headers=admin.headers))]
    assert keys == ["overview", "income", "orders", "jobs", "transport", "disputes", "users", "trust", "marketplace"]
    assert client.get(f"{ANALYTICS}/nope", headers=admin.headers).status_code == 422


def test_period_rules(client, admin):  # noqa: F811
    # The default is the last 30 Pakistan days, by day; past 62 days the charts go by month.
    p = make_period(None, None, now=datetime(2019, 1, 10, 20, 0, tzinfo=UTC))  # 11 Jan, 01:00 in Pakistan
    assert (p.start, p.end, p.interval, len(p.buckets())) == (date(2018, 12, 13), date(2019, 1, 11), "day", 30)
    out = p.out()
    assert (out.previous_start, out.previous_end) == (date(2018, 11, 13), date(2018, 12, 12))
    long = make_period(date(2019, 1, 15), date(2019, 4, 2))
    assert long.interval == "month" and long.buckets() == [date(2019, m, 1) for m in (1, 2, 3, 4)]
    r = client.get(f"{ANALYTICS}/orders", headers=admin.headers, params={"start": "2019-02-01", "end": "2019-01-31"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "PERIOD_INVALID"
    r = client.get(f"{ANALYTICS}/orders", headers=admin.headers, params={"start": "2015-01-01", "end": "2019-01-01"})
    assert r.json()["error"]["code"] == "PERIOD_INVALID"


@pytest.mark.parametrize("key", ["overview", "income", "orders", "jobs", "transport", "disputes", "users", "trust",
                                 "marketplace"])
def test_every_report_builds_by_day_and_by_month(client, admin, key):  # noqa: F811
    for start, end in ((date(2026, 12, 1), date(2026, 12, 31)), (date(2026, 1, 1), date(2026, 12, 31))):
        rep = report(client, admin, key, start, end)
        assert rep["key"] == key and rep["metrics"] and rep["tables"]
        for s in rep["series"]:
            assert len(s["points"]) == (31 if start.month == 12 else 12)
            assert all(set(pt["values"]) == {line["key"] for line in s["lines"]} for pt in s["points"])
        for t in rep["tables"]:
            keys = {c["key"] for c in t["columns"]}
            assert all(set(row) >= keys for row in t["rows"]), t["key"]


# ---------- money ----------

def test_commission_rate_is_kept_on_each_order_and_job(client, db, admin, placed):  # noqa: F811
    setting = f"{API}/admin/settings/commission_percent"
    assert ok(client.get(setting, headers=admin.headers))["value"] == 5
    assert client.put(setting, headers=admin.headers, json={"value": 150}).json()["error"]["code"] == \
        "SETTING_VALUE_INVALID"
    ok(client.put(setting, headers=admin.headers, json={"value": 7.5}))
    try:
        _, _, _, o = placed()
        assert float(db.get(Order, o["id"]).commission_percent) == 7.5
    finally:
        ok(client.put(setting, headers=admin.headers, json={"value": 5.0}))


def test_income_adds_commission_and_transport_and_lists_what_each_provider_owes(
        client, db, admin, placed, craftsmen):  # noqa: F811
    seller, _, o = completed_order(client, placed, price=1000, qty=2, quantity=2)
    # Placed on 10 March; completed at 20:00 UTC on the 10th, which is the 11th in Pakistan.
    move_order(db, o["id"], datetime(2019, 3, 10, 6, tzinfo=UTC), datetime(2019, 3, 10, 20, tzinfo=UTC),
               commission_percent=10, delivery_method="platform_arranged", delivery_fee=300, total=2300)
    _, c, job_id = completed_job(client, db, craftsmen)
    db.execute(update(Job).where(Job.id == job_id).values(completed_at=datetime(2019, 3, 20, 8, tzinfo=UTC),
                                                          commission_percent=5))
    db.commit()
    job = db.get(Job, job_id)
    labour = db.scalar(select(Quote.labour_fee).where(Quote.id == job.quote_id))

    rep = report(client, admin, "income", date(2019, 3, 1), date(2019, 3, 31))
    assert metric(rep, "order_commission") == (200, 0)  # 10% of Rs 2,000 of items
    assert metric(rep, "job_commission") == (round(labour * 5 / 100), 0)
    assert metric(rep, "transport") == (300, 0)
    assert metric(rep, "recraft_income")[0] == 200 + round(labour * 5 / 100) + 300
    assert metric(rep, "sales")[0] == 2300 + job.agreed_total

    [series] = rep["series"]
    by_day = {pt["bucket"]: pt["values"] for pt in series["points"]}
    assert by_day["2019-03-11"] == {"commission": 200, "transport": 300}  # Pakistan date
    assert by_day["2019-03-10"] == {"commission": 0, "transport": 0}
    assert by_day["2019-03-20"]["commission"] == round(labour * 5 / 100)

    sources = {r["source"]: r for r in table(rep, "income_by_source")}
    assert (sources["Material orders"]["completed"], sources["Material orders"]["recraft"]) == (1, 200)
    assert sources["ReCraft transport"]["recraft"] == 300
    owed = {r["name"]: r for r in table(rep, "owed")}
    assert (owed["Leftover Ply Co"]["orders"], owed["Leftover Ply Co"]["commission"]) == (1, 200)
    assert owed["Ustad Workshop"]["jobs"] >= 1

    # Outside the period nothing counts.
    assert metric(report(client, admin, "income", date(2019, 4, 1), date(2019, 4, 30)), "order_commission") == \
        (0, 200)


# ---------- orders and disputes ----------

def test_orders_report_counts_the_period_cohort(client, db, admin, placed):  # noqa: F811
    _, _, done = completed_order(client, placed)
    _, buyer, _, gone = placed()
    ok(act(client, buyer, gone["id"], "cancel"))
    when = datetime(2019, 5, 2, 9, tzinfo=UTC)
    move_order(db, done["id"], when, when + timedelta(hours=6))
    move_order(db, gone["id"], when, None)

    rep = report(client, admin, "orders", date(2019, 5, 1), date(2019, 5, 31))
    assert metric(rep, "placed") == (2, 0)
    assert metric(rep, "completed") == (1, 0)
    assert metric(rep, "completion_rate")[0] == 50.0
    assert metric(rep, "hours_to_complete")[0] == 6.0
    funnel = {r["stage"]: r["orders"] for r in table(rep, "funnel")}
    assert funnel == {"Placed": 2, "Accepted by the seller": 1, "Ready for pickup or delivery": 1, "Completed": 1}
    assert {(r["who"], r["outcome"], r["orders"]) for r in table(rep, "ended")} == {("Buyer", "Cancelled", 1)}
    assert {r["method"] for r in table(rep, "delivery")} == {"Self pickup"}


def test_disputes_report(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    for step in ("confirm", "ready"):
        ok(act(client, seller, o["id"], step))
    ok(dispute(client, buyer, o["id"]))
    did = db.scalar(select(Dispute.id).where(Dispute.order_id == o["id"]))
    ok(resolve(client, admin, did, "settled"))
    opened = datetime(2019, 7, 3, 5, tzinfo=UTC)
    db.execute(update(Dispute).where(Dispute.id == did).values(created_at=opened,
                                                               resolved_at=opened + timedelta(hours=30)))
    db.commit()

    rep = report(client, admin, "disputes", date(2019, 7, 1), date(2019, 7, 31))
    assert metric(rep, "opened") == (1, 0)
    assert metric(rep, "resolved") == (1, 0)
    assert metric(rep, "hours_to_resolve")[0] == 30.0
    assert table(rep, "outcomes") == [{"outcome": "Settled: a middle ground", "disputes": 1, "hours": 30.0}]
    assert table(rep, "raised_by") == [{"who": "Buyer or customer", "disputes": 1}]
    [row] = table(rep, "list")
    assert (row["subject"], row["against"], row["result"]) == (f"Order RC-{o['id']}", "Leftover Ply Co",
                                                               "Settled: a middle ground")
    assert table(rep, "providers")[0]["by_buyer"] == 1


# ---------- downloads ----------

def test_csv_and_pdf_downloads(client, db, admin, placed):  # noqa: F811
    _, _, o = completed_order(client, placed, price=700)
    move_order(db, o["id"], datetime(2019, 9, 4, tzinfo=UTC), datetime(2019, 9, 5, tzinfo=UTC))
    params = {"start": "2019-09-01", "end": "2019-09-30"}

    r = client.get(f"{ANALYTICS}/income/export", headers=admin.headers, params={**params, "format": "csv"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert r.headers["content-disposition"] == 'attachment; filename="recraft-income-2019-09-01-to-2019-09-30.csv"'
    assert r.content.startswith(b"\xef\xbb\xbf")  # Excel reads UTF-8 with a byte-order mark
    text = r.content.decode("utf-8-sig")
    assert "ReCraft: ReCraft income" in text and "Commission owed by seller and craftsman" in text
    assert "Commission on orders,35,0,,rs" in text  # raw numbers: 5% of Rs 700

    r = client.get(f"{ANALYTICS}/disputes/export", headers=admin.headers, params={**params, "format": "pdf"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 5000
    assert r.headers["content-disposition"].endswith('recraft-disputes-2019-09-01-to-2019-09-30.pdf"')
