"""A seller's and a craftsman's own insights and statements.

The test database is shared, so each test moves its rows to a month in 2018 (before every
other test's data, including the admin analytics tests in 2019) and asks for that month only.
"""

from datetime import UTC, date, datetime

from sqlalchemy import select, update

from app.models import Job, Order, Quote
from tests.actors import make_actor
from tests.helpers import API
from tests.test_analytics import completed_order, metric, move_order, ok, table
from tests.test_order_flow import act, admin, placed, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen  # noqa: F401 (fixture)
from tests.test_reviews import complete_order, completed_job, product_order

SELLER = f"{API}/sellers/me/insights"
CRAFTSMAN = f"{API}/craftsmen/me/insights"


def insights(client, actor, url, start, end, status=200):
    return ok(client.get(url, headers=actor.headers, params={"start": start.isoformat(), "end": end.isoformat()}),
              status)


def test_only_the_provider_sees_their_insights(client, db):
    buyer = make_actor(client, db, "buyer")
    seller = make_actor(client, db, "seller")
    assert client.get(SELLER).status_code == 401
    assert client.get(SELLER, headers=buyer.headers).json()["error"]["code"] == "CAPABILITY_REQUIRED"
    assert client.get(CRAFTSMAN, headers=seller.headers).json()["error"]["code"] == "CAPABILITY_REQUIRED"
    rep = ok(client.get(SELLER, headers=seller.headers))
    assert rep["key"] == "seller" and rep["period"]["days"] == 30
    bad = client.get(SELLER, headers=seller.headers, params={"start": "2018-02-01", "end": "2018-01-01"})
    assert bad.json()["error"]["code"] == "PERIOD_INVALID"


def test_seller_earnings_and_commission_count_only_their_own_orders(client, db, placed):  # noqa: F811
    seller, _, o = completed_order(client, placed, price=1000, qty=2, quantity=2)
    move_order(db, o["id"], datetime(2018, 6, 9, 6, tzinfo=UTC), datetime(2018, 6, 10, 8, tzinfo=UTC),
               commission_percent=10, delivery_method="platform_arranged", delivery_fee=300, total=2300)
    _, _, other = completed_order(client, placed, price=5000)  # another seller, same month
    move_order(db, other["id"], datetime(2018, 6, 9, 6, tzinfo=UTC), datetime(2018, 6, 10, 9, tzinfo=UTC),
               commission_percent=10)

    rep = insights(client, seller, SELLER, date(2018, 6, 1), date(2018, 6, 30))
    assert metric(rep, "received") == (1, 0)
    assert metric(rep, "completed") == (1, 0)
    assert metric(rep, "completion_rate")[0] == 100.0
    assert metric(rep, "commission") == (200, 0)  # 10% of Rs 2,000 of items
    assert metric(rep, "earnings") == (1800, 0)  # Rs 2,300 less commission and the ReCraft transport fee
    assert metric(rep, "rating")[0] is None
    [row] = table(rep, "statement")
    assert row | {"items": ""} == {"completed": "2018-06-10", "order": f"Order #{o['id']}", "items": "",
                                   "delivery": "ReCraft transport", "items_total": 2000, "delivery_fee": 300,
                                   "rate": 10, "commission": 200, "earnings": 1800}
    assert [r["pieces"] for r in table(rep, "best")] == [2]
    money = {s["key"]: s for s in rep["series"]}["money"]
    day = {pt["bucket"]: pt["values"] for pt in money["points"]}["2018-06-10"]
    assert day == {"earnings": 1800, "commission": 200}
    assert metric(insights(client, seller, SELLER, date(2018, 7, 1), date(2018, 7, 31)), "earnings") == (0, 1800)


def test_craftsman_insights_add_jobs_and_product_orders(client, db, admin, craftsmen):  # noqa: F811
    _, c, job_id = completed_job(client, db, craftsmen)
    db.execute(update(Job).where(Job.id == job_id).values(completed_at=datetime(2018, 8, 5, 8, tzinfo=UTC),
                                                          commission_percent=5))
    db.commit()
    job = db.get(Job, job_id)
    labour = db.scalar(select(Quote.labour_fee).where(Quote.id == job.quote_id))
    _, buyer, _, oid = product_order(client, db, admin, craftsman=c, title="Insight shelf")
    complete_order(client, c, oid)
    db.execute(update(Order).where(Order.id == oid).values(completed_at=datetime(2018, 8, 20, 8, tzinfo=UTC),
                                                           commission_percent=10))
    db.commit()
    order = db.get(Order, oid)

    rep = insights(client, c, CRAFTSMAN, date(2018, 8, 1), date(2018, 8, 31))
    job_commission = round(labour * 5 / 100)
    order_commission = round(order.items_total * 10 / 100)
    assert metric(rep, "jobs_completed") == (1, 0)
    assert metric(rep, "products_sold") == (1, 0)
    assert metric(rep, "commission") == (job_commission + order_commission, 0)
    assert metric(rep, "earnings")[0] == job.agreed_total - job_commission + order.total - order_commission
    rows = table(rep, "statement")
    assert [(r["sale"], r["commission"]) for r in rows] == [(f"Job #{job_id}", job_commission),
                                                            (f"Order #{oid}", order_commission)]
    assert rows[0]["base"] == labour and rows[1]["what"] == "Insight shelf"
    assert [r["title"] for r in table(rep, "products")] == ["Insight shelf"]
    assert not any(m["key"] == "views" for m in rep["metrics"])


def test_statement_downloads(client, db, placed):  # noqa: F811
    seller, _, o = completed_order(client, placed)
    move_order(db, o["id"], datetime(2018, 9, 3, 6, tzinfo=UTC), datetime(2018, 9, 3, 9, tzinfo=UTC))
    params = {"start": "2018-09-01", "end": "2018-09-30"}

    r = client.get(f"{SELLER}/statement", headers=seller.headers, params=params | {"format": "csv"})
    assert r.status_code == 200, r.text
    name = "recraft-seller-statement-2018-09-01-to-2018-09-30.csv"
    assert r.headers["content-disposition"] == f'attachment; filename="{name}"'
    text = r.content.decode("utf-8-sig")
    assert "Seller insights" in text and "Completed orders" in text and f"Order #{o['id']}" in text

    r = client.get(f"{SELLER}/statement", headers=seller.headers, params=params)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert r.headers["content-disposition"].endswith('-statement-2018-09-01-to-2018-09-30.pdf"')
