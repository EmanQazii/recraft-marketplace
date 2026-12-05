"""Phase 23 extras: saved items (4.11), reports (5.12), the reclaimed-material tag (7.2),
seller and craftsman statistics (7.1) and the admin overview."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.models import AdminLog, Listing, Notification, Order, RequestInvitation, Template
from tests.actors import make_actor
from tests.helpers import API
from tests.test_job_flow import act as job_act
from tests.test_job_flow import started
from tests.test_order_flow import act, placed  # noqa: F401 (fixture)
from tests.test_orders import NEAR, admin, cheap, code, order, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen, quote, send  # noqa: F401 (fixtures)
from tests.test_reviews import complete_order, product_order

SAVED = f"{API}/saved"
REPORTS = f"{API}/reports"


def ok(r, status=200):
    assert r.status_code == status, r.text
    return r.json()


# ---------- saved items (4.11) ----------

def test_save_list_and_unsave_every_type(client, db, admin, placed, loaded_templates):  # noqa: F811
    seller, buyer, listing, _ = placed(quantity=3)
    craftsman, _, pid, _ = product_order(client, db, admin, title="Saved stool")
    tid = db.scalar(select(Template.id).where(Template.status == "published").order_by(Template.id).limit(1))

    first = ok(client.post(f"{SAVED}/listing/{listing['id']}", headers=buyer.headers), 201)
    assert first["available"] and first["title"] == listing["title"] and first["price"] == listing["price"]
    assert ok(client.post(f"{SAVED}/listing/{listing['id']}", headers=buyer.headers))["item_id"] == listing["id"]
    ok(client.post(f"{SAVED}/product/{pid}", headers=buyer.headers), 201)
    ok(client.post(f"{SAVED}/template/{tid}", headers=buyer.headers), 201)
    ok(client.post(f"{SAVED}/craftsman/{craftsman.craftsman_id}", headers=buyer.headers), 201)

    ids = ok(client.get(f"{SAVED}/ids", headers=buyer.headers))
    assert ids == {"listing": [listing["id"]], "template": [tid], "product": [pid],
                   "craftsman": [craftsman.craftsman_id]}
    page = ok(client.get(SAVED, headers=buyer.headers))
    assert page["total"] == 4
    assert [i["item_type"] for i in page["items"]] == ["craftsman", "template", "product", "listing"]  # newest first
    slugs = {i["item_type"]: i["slug"] for i in page["items"]}
    assert slugs["template"] == db.scalar(select(Template.slug).where(Template.id == tid))
    assert slugs["listing"] is None and slugs["product"] is None  # only projects open by slug
    assert [i["item_id"] for i in ok(client.get(SAVED, headers=buyer.headers, params={"type": "product"}))["items"]] \
        == [pid]

    # An item that stops being public stays in the list, marked unavailable.
    ok(client.post(f"{API}/listings/{listing['id']}/archive", headers=seller.headers))
    gone = ok(client.get(SAVED, headers=buyer.headers, params={"type": "listing"}))["items"][0]
    assert not gone["available"] and gone["title"] == listing["title"]
    assert code(client.post(f"{SAVED}/listing/{listing['id']}", headers=make_actor(client, db, "buyer").headers)) \
        == "NOT_FOUND"  # cannot save it any more

    assert client.delete(f"{SAVED}/listing/{listing['id']}", headers=buyer.headers).status_code == 204
    assert client.delete(f"{SAVED}/listing/{listing['id']}", headers=buyer.headers).status_code == 204  # idempotent
    assert ok(client.get(f"{SAVED}/ids", headers=buyer.headers))["listing"] == []


def test_saving_needs_a_public_item_and_a_buyer(client, db, admin):  # noqa: F811
    buyer = make_actor(client, db, "buyer")
    assert code(client.post(f"{SAVED}/listing/999999", headers=buyer.headers)) == "NOT_FOUND"
    pending = make_actor(client, db, "pending_craftsman")
    assert code(client.post(f"{SAVED}/craftsman/{pending.craftsman_id}", headers=buyer.headers)) == "NOT_FOUND"
    assert client.post(f"{SAVED}/plan/1", headers=buyer.headers).status_code == 422
    assert code(client.get(SAVED, headers=admin.headers)) == "ADMIN_NOT_ALLOWED"
    assert client.get(SAVED).status_code == 401


# ---------- reports (5.12) ----------

def test_report_reaches_the_admin_and_is_resolved(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, _ = placed(quantity=2)
    body = {"target_type": "listing", "target_id": listing["id"], "reason": "wrong_information",
            "details": "  Says grade A,   it is   warped "}
    r = ok(client.post(REPORTS, headers=buyer.headers, json=body), 201)
    assert r["status"] == "open" and r["target_label"] == listing["title"]
    assert r["details"] == "Says grade A, it is warped"
    assert code(client.post(REPORTS, headers=buyer.headers, json=body)) == "REPORT_EXISTS"
    other = make_actor(client, db, "buyer")
    ok(client.post(REPORTS, headers=other.headers, json={**body, "reason": "scam"}), 201)

    queue = ok(client.get(f"{API}/admin/reports", headers=admin.headers,
                          params={"target_type": "listing", "target_id": listing["id"]}))
    assert [x["id"] for x in queue["items"]][0] == r["id"]  # oldest first
    first = queue["items"][0]
    assert first["reporter"]["user_id"] == buyer.user_id and first["target_owner"]["user_id"] == seller.user_id
    assert first["open_reports_on_target"] == 2

    resolve = f"{API}/admin/reports/{r['id']}/resolve"
    assert client.post(resolve, headers=admin.headers, json={}).status_code == 422  # say what was done
    done = ok(client.post(resolve, headers=admin.headers, json={"reason": "Listing removed"}))
    assert done["status"] == "actioned" and done["handled_by"] == admin.user_id and done["open_reports_on_target"] == 1
    assert code(client.post(resolve, headers=admin.headers, json={"reason": "Again"})) == "ILLEGAL_TRANSITION"
    db.expire_all()
    log = db.scalars(select(AdminLog).where(AdminLog.entity_type == "report", AdminLog.entity_id == r["id"])).one()
    assert log.action == "report.resolve" and log.note == "Listing removed"
    note = db.scalars(select(Notification).where(Notification.user_id == buyer.user_id,
                                                 Notification.type == "report.actioned")).one()
    assert "Listing removed" not in (note.body or "")  # the admin's note stays internal

    mine = ok(client.get(f"{REPORTS}/mine", headers=buyer.headers))["items"]
    assert [(x["id"], x["status"]) for x in mine] == [(r["id"], "actioned")]
    ok(client.post(REPORTS, headers=buyer.headers, json=body), 201)  # allowed again once handled

    other_id = queue["items"][1]["id"]
    assert ok(client.post(f"{API}/admin/reports/{other_id}/dismiss", headers=admin.headers))["status"] == "dismissed"
    handled = ok(client.get(f"{API}/admin/reports", headers=admin.headers,
                            params={"status": "all", "target_id": listing["id"], "target_type": "listing"}))
    assert handled["total"] == 3


def test_report_targets_and_who_may_report(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    base = {"reason": "harassment"}
    assert code(client.post(REPORTS, headers=c.headers, json={**base, "target_type": "craftsman",
                                                              "target_id": c.craftsman_id})) == "REPORT_NOT_ALLOWED"
    assert code(client.post(REPORTS, headers=customer.headers, json={**base, "target_type": "user",
                                                                     "target_id": customer.user_id})) \
        == "REPORT_NOT_ALLOWED"
    outsider = make_actor(client, db, "buyer")
    job_body = {**base, "target_type": "job", "target_id": job["id"]}
    assert code(client.post(REPORTS, headers=outsider.headers, json=job_body)) == "NOT_A_PARTY"
    r = ok(client.post(REPORTS, headers=customer.headers, json=job_body), 201)
    assert r["target_label"].startswith(f"Job #{job['id']}")
    ok(client.post(REPORTS, headers=c.headers, json=job_body), 201)  # either party
    ok(client.post(REPORTS, headers=outsider.headers, json={**base, "target_type": "user",
                                                            "target_id": c.user_id}), 201)
    assert code(client.post(REPORTS, headers=outsider.headers, json={**base, "target_type": "product",
                                                                     "target_id": 999999})) == "NOT_FOUND"
    assert client.post(REPORTS, headers=outsider.headers, json={"target_type": "listing", "target_id": 1,
                                                                "reason": "other"}).status_code == 422


# ---------- reclaimed-material tag (7.2) ----------

def test_reclaimed_tag_is_verified_only_through_a_completed_order(client, db, admin, sellers):  # noqa: F811
    seller = sellers()
    listing = cheap(client, db, seller, admin, quantity=3)
    craftsman = make_actor(client, db, "craftsman")
    oid = ok(order(client, craftsman, listing_id=listing["id"], quantity=1, delivery_method="pickup",
                   ship_to={"location": NEAR}), 201)["orders"][0]["id"]
    _, buyer, pid, _ = product_order(client, db, admin, craftsman=craftsman, title="Reclaimed shelf")

    options = ok(client.get(f"{API}/craftsmen/me/products/source-options", headers=craftsman.headers))
    assert [o["order_id"] for o in options["orders"]] == [oid] and options["jobs"] == []

    sources = f"{API}/products/{pid}/sources"
    tag = ok(client.put(sources, headers=craftsman.headers, json={"sources": [
        {"order_id": oid}, {"listing_id": listing["id"], "note": "  The offcut  "}]}))["reclaimed"]
    assert not tag["verified"] and tag["reused_kg"] is None  # the order is only placed
    assert [(s["kind"], s["verified"]) for s in tag["sources"]] == [("order", False), ("listing", False)]
    assert tag["sources"][1]["note"] == "The offcut" and tag["sources"][0]["weight_kg"] > 0

    complete_order(client, seller, oid)
    detail = ok(client.get(f"{API}/products/{pid}"))
    public = detail["reclaimed"]
    assert public["verified"] and [s["verified"] for s in public["sources"]] == [True, True]
    assert "order_id" not in public["sources"][0]  # order and job ids stay private
    order_kg = public["sources"][0]["weight_kg"]
    assert public["reused_kg"] == round(order_kg + public["sources"][1]["weight_kg"], 2)

    cards = ok(client.get(f"{API}/products", params={"reclaimed": True, "craftsman_id": craftsman.craftsman_id,
                                                      "in_stock": False}))["items"]
    assert [(c["id"], c["reclaimed"], c["reclaimed_verified"]) for c in cards] == [(pid, True, True)]

    ok(client.put(sources, headers=craftsman.headers, json={"sources": []}))
    assert ok(client.get(f"{API}/products/{pid}"))["reclaimed"] is None
    assert buyer  # the product order's buyer is not involved in the tag


def test_reclaimed_sources_must_be_the_craftsmans_own(client, db, admin, placed, craftsmen):  # noqa: F811
    _, _, _, someone_elses = placed()
    customer, c, job = started(client, db, craftsmen)
    _, _, pid, _ = product_order(client, db, admin, craftsman=c, title="Offcut box")
    sources = f"{API}/products/{pid}/sources"
    r = client.put(sources, headers=c.headers, json={"sources": [{"order_id": someone_elses["id"]}]})
    assert code(r) == "SOURCE_NOT_ALLOWED" and r.json()["error"]["details"]["reason"] == "not_your_order"
    r = client.put(sources, headers=c.headers, json={"sources": [{"job_id": job["id"]}]})
    assert r.json()["error"]["details"]["reason"] == "job_not_completed"
    ok(job_act(client, c, job["id"], "ready"))
    ok(job_act(client, c, job["id"], "complete"))
    tag = ok(client.put(sources, headers=c.headers, json={"sources": [{"job_id": job["id"]}]}))["reclaimed"]
    assert tag["sources"][0]["kind"] == "job" and not tag["verified"]  # no completed material order behind it
    assert client.put(sources, headers=c.headers, json={"sources": [{"job_id": 1, "order_id": 1}]}).status_code == 422
    assert client.put(sources, headers=c.headers,
                      json={"sources": [{"listing_id": 5}, {"listing_id": 5}]}).status_code == 422
    assert code(client.put(sources, headers=make_actor(client, db, "craftsman").headers,
                           json={"sources": []})) == "NOT_OWNER"
    assert code(client.put(sources, headers=customer.headers, json={"sources": []})) == "CAPABILITY_REQUIRED"


# ---------- statistics (7.1) ----------

def test_seller_stats_match_the_orders(client, db, admin, sellers):  # noqa: F811
    seller = sellers()
    listing = cheap(client, db, seller, admin, quantity=10, price=100)
    ids = []
    for qty in (2, 1, 1, 3):
        buyer = make_actor(client, db, "buyer")
        ids.append(ok(order(client, buyer, listing_id=listing["id"], quantity=qty, delivery_method="pickup",
                            ship_to={"location": NEAR}), 201)["orders"][0]["id"])
    complete_order(client, seller, ids[0])  # answered, sold 2 for Rs 200
    ok(act(client, seller, ids[1], "reject", reason="Out of stock"))  # answered
    db.execute(update(Order).where(Order.id == ids[2]).values(expires_at=datetime.now(UTC) - timedelta(hours=1)))
    db.commit()  # overdue: missed; ids[3] is still waiting

    s = ok(client.get(f"{API}/me/stats", headers=seller.headers))
    assert s["craftsman"] is None
    st = s["seller"]
    assert st["sales_count"] == 1 and st["sales_total"] == 200 and st["units_sold"] == 2
    assert st["response_rate"] == {"rate": round(2 / 3, 4), "answered": 2, "missed": 1}
    assert st["orders_by_status"] == {"completed": 1, "rejected": 1, "placed": 2}
    assert [x["listing_id"] for x in st["top_listings"]] == [listing["id"]]
    assert st["top_listings"][0]["project_count"] >= 0 and st["listings_by_status"] == {"active": 1}

    # The sweep stores the expiry (and leaves no overdue order behind for other tests); still missed.
    from app.services.order_flow import expire_due
    assert ids[2] in expire_due(db)
    again = ok(client.get(f"{API}/me/stats", headers=seller.headers))["seller"]
    assert again["response_rate"] == st["response_rate"]
    assert again["orders_by_status"] == {"completed": 1, "rejected": 1, "placed": 1, "expired": 1}


def test_craftsman_stats_match_quotes_and_jobs(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen, labour_fee=3000)
    ok(job_act(client, c, job["id"], "ready"))
    ok(job_act(client, c, job["id"], "complete"))
    # Declined, quoted-and-waiting, and one left past its response window.
    for _ in range(3):
        ok(send(client, make_actor(client, db, "buyer"), [c]), 201)
    invs = list(db.scalars(select(RequestInvitation).where(RequestInvitation.craftsman_id == c.craftsman_id,
                                                           RequestInvitation.status == "requested")
                           .order_by(RequestInvitation.id)))
    ok(client.post(f"{API}/requests/{invs[0].request_id}/decline", headers=c.headers, json={"reason": "Booked"}))
    ok(quote(client, c, invs[1].request_id), 201)
    db.execute(update(RequestInvitation).where(RequestInvitation.id == invs[2].id)
               .values(expires_at=datetime.now(UTC) - timedelta(hours=1)))
    db.commit()

    st = ok(client.get(f"{API}/me/stats", headers=c.headers))["craftsman"]
    assert st["jobs_completed"] == 1 and st["jobs_active"] == 0 and st["jobs_by_status"] == {"completed": 1}
    assert st["job_earnings"] == job["agreed_total"]
    assert st["quotes"] == {"invitations": 4, "quoted": 2, "accepted": 1, "waiting": 1, "acceptance_ratio": 1.0}
    assert st["response_rate"] == {"rate": 0.75, "answered": 3, "missed": 1}
    assert st["rating_avg"] is None and st["rating_count"] == 0

    assert ok(client.get(f"{API}/me/stats", headers=customer.headers)) == {"seller": None, "craftsman": None}
    pending = make_actor(client, db, "pending_seller")
    assert ok(client.get(f"{API}/me/stats", headers=pending.headers))["seller"] is None


def test_craftsman_product_sales_in_stats(client, db, admin):  # noqa: F811
    craftsman, _, _, oid = product_order(client, db, admin, title="Stats lamp")
    complete_order(client, craftsman, oid)
    st = ok(client.get(f"{API}/me/stats", headers=craftsman.headers))["craftsman"]
    assert st["product_sales_count"] == 1 and st["product_sales_total"] == 900
    assert st["products_by_status"] == {"sold_out": 1}


# ---------- admin overview ----------

def test_admin_overview_counts_the_queues(client, db, admin, placed):  # noqa: F811
    url = f"{API}/admin/overview"
    before = ok(client.get(url, headers=admin.headers))
    _, buyer, listing, _ = placed(quantity=2)
    ok(client.post(REPORTS, headers=buyer.headers,
                   json={"target_type": "listing", "target_id": listing["id"], "reason": "spam"}), 201)
    make_actor(client, db, "pending_craftsman")
    db.execute(update(Listing).where(Listing.id == listing["id"]).values(status="pending_review"))
    db.commit()

    after = ok(client.get(url, headers=admin.headers))
    q0, q1 = before["queues"], after["queues"]
    assert q1["reports"] == q0["reports"] + 1
    assert q1["craftsman_approvals"] == q0["craftsman_approvals"] + 1
    assert q1["listings"] == q0["listings"] + 1
    assert after["users"]["total"] == before["users"]["total"] + 3  # the seller, the buyer, the craftsman
    assert after["orders_by_status"].get("placed", 0) == before["orders_by_status"].get("placed", 0) + 1
    assert code(client.get(url, headers=buyer.headers)) == "ADMIN_REQUIRED"
