"""Job lifecycle (phase 19, tasks 6.4 and 6.5, section 9). Exit check: T21 (every legal job
move passes; one illegal move per state is 409) and T25 (a linked material order rejected
during materials_pending: the customer can re-source or cancel, and the settlement is
recorded)."""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import AdminLog, Job, JobStatusHistory, Listing, Order, Quote, RequestInvitation, ServiceRequest
from app.services import job_flow
from tests.actors import make_actor
from tests.helpers import API
from tests.test_jobs import JOBS, accept, line, mixed_request, quoted
from tests.test_orders import admin, cheap, code, sellers, stock  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen, quote, send, set_rows  # noqa: F401 (fixtures)

ORDERS = f"{API}/orders"
DISPUTES = f"{API}/admin/disputes"
TOTAL = 2500 + 1200 + 150  # quote_body: labour, the craftsman's own ply, extras


def act(client, actor, job_id, action, **body):
    return client.post(f"{JOBS}/{job_id}/{action}", headers=actor.headers, json=body or None)


def job_of(client, actor, job_id) -> dict:
    r = client.get(f"{JOBS}/{job_id}", headers=actor.headers)
    assert r.status_code == 200, r.text
    return r.json()


def started(client, db, craftsmen, **quote_over) -> tuple:  # noqa: F811
    """A job with no linked orders, so it is in_progress from acceptance."""
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    r = send(client, customer, [c])
    assert r.status_code == 201, r.text
    q = quote(client, c, r.json()["id"], **quote_over)
    assert q.status_code == 201, q.text
    job = accept(client, customer, q.json()["invitations"][0]["quote"]["id"]).json()["job"]
    assert job["status"] == "in_progress"
    return customer, c, job


def pending(client, db, sellers, admin, craftsmen, units=1):  # noqa: F811
    """A job waiting for one linked material order from a seller (materials_pending)."""
    seller = sellers()
    listing = cheap(client, db, seller, admin, title="Ply for the job", price=400, quantity=3)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]), line(listing, units))
    job = accept(client, customer, q["id"]).json()["job"]
    assert job["status"] == "materials_pending"
    return customer, c, seller, listing, job


def cancel_body(**over):
    return {"reason": "Customer moved to another city", **over}


def statuses(db, job_id) -> list[str]:
    return list(db.scalars(select(JobStatusHistory.to_status).where(JobStatusHistory.job_id == job_id)
                           .order_by(JobStatusHistory.id)))


def shift(db, job_id, **values):
    set_rows(db, Job, [job_id], **values)


def long_ago(days) -> datetime:
    return datetime.now(UTC) - timedelta(days=days)


def resolve(client, admin_, did, outcome, note="Decided from the history", **extra):  # noqa: F811
    return client.post(f"{DISPUTES}/{did}/resolve", headers=admin_.headers,
                       json={"outcome": outcome, "note": note, **extra})


# ---------- T21: every legal move, one illegal move per state ----------

def test_t21_the_happy_path_through_every_state(client, db, admin, sellers, craftsmen):  # noqa: F811
    customer, c, seller, listing, job = pending(client, db, sellers, admin, craftsmen)
    jid = job["id"]
    assert act(client, c, jid, "ready").status_code == 409  # materials_pending -> ready is illegal

    [o] = job["orders"]
    r = client.post(f"{ORDERS}/{o['id']}/confirm", headers=seller.headers)
    assert r.status_code == 200, r.text
    j = job_of(client, customer, jid)
    assert j["status"] == "in_progress"  # every linked order confirmed -> in_progress (system)
    assert j["started_at"] and j["agreed_date"] == (datetime.now(UTC) + timedelta(days=5)).date().isoformat()
    assert j["history"][-1]["actor_type"] == "system"

    assert code(act(client, c, jid, "complete")) == "ILLEGAL_TRANSITION"  # in_progress -> completed
    assert code(act(client, customer, jid, "ready")) == "ILLEGAL_TRANSITION"  # only the craftsman
    r = act(client, c, jid, "ready", note="Varnish dry")
    assert r.status_code == 200 and r.json()["status"] == "ready" and r.json()["ready_at"]

    assert code(act(client, c, jid, "cancel", **cancel_body())) == "ILLEGAL_TRANSITION"  # ready -> cancelled
    assert "complete" in job_of(client, c, jid)["actions"]
    r = act(client, c, jid, "complete")
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["status"] == "completed" and done["final_received"] and done["completed_at"]
    assert [(p["kind"], p["amount"]) for p in done["payments"]] == [("final", done["agreed_total"])]
    assert code(act(client, c, jid, "ready")) == "ILLEGAL_TRANSITION"  # completed -> ready

    r = act(client, customer, jid, "dispute", reason="The shelf wobbles")
    assert r.status_code == 200 and r.json()["status"] == "disputed"
    assert code(act(client, c, jid, "complete")) == "ILLEGAL_TRANSITION"  # disputed -> completed by a party
    assert statuses(db, jid) == ["accepted", "materials_pending", "in_progress", "ready", "completed", "disputed"]


@pytest.mark.parametrize("outcome", ["completed", "cancelled", "settled"])
def test_t21_admin_resolves_a_job_dispute(client, db, admin, craftsmen, outcome):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    act(client, c, job["id"], "ready")
    r = act(client, customer, job["id"], "dispute", reason="Not what we agreed")
    assert r.status_code == 200
    did = r.json()["dispute"]["id"]

    queue = client.get(DISPUTES, headers=admin.headers, params={"subject": "job", "job_id": job["id"]}).json()
    [row] = queue["items"]
    assert row["subject"] == "job" and row["job"]["status"] == "disputed" and row["order"] is None
    assert (row["raised_by"]["role"], row["other_party"]["role"]) == ("customer", "craftsman")
    detail = client.get(f"{DISPUTES}/{did}", headers=admin.headers).json()
    assert detail["job_detail"]["my_role"] == "admin" and detail["order_detail"] is None

    assert resolve(client, admin, did, outcome, restore_stock=True).status_code == 422  # orders only
    r = resolve(client, admin, did, outcome)
    assert r.status_code == 200, r.text
    assert r.json()["job_detail"]["status"] == outcome and r.json()["outcome"] == outcome
    assert job_of(client, customer, job["id"])["dispute"]["status"] == "resolved"
    assert code(resolve(client, admin, did, "settled")) == "DISPUTE_NOT_OPEN"
    log = db.scalars(select(AdminLog).where(AdminLog.action == "job_dispute.resolve",
                                            AdminLog.entity_id == job["id"])).one()
    assert log.entity_type == "job"
    # A terminal state has no way out: one illegal move each.
    assert act(client, c, job["id"], "ready").status_code == 409
    assert code(act(client, customer, job["id"], "dispute", reason="Again")) in ("ILLEGAL_TRANSITION",
                                                                                  "DISPUTE_EXISTS")


def test_t21_cancel_from_in_progress_by_either_party(client, db, craftsmen):  # noqa: F811
    for who in ("customer", "craftsman"):
        customer, c, job = started(client, db, craftsmen)
        actor = customer if who == "customer" else c
        assert act(client, c, job["id"], "payments", kind="advance", amount=1000).status_code == 201
        assert act(client, actor, job["id"], "cancel", **cancel_body(refund_amount=1001)).status_code == 422
        r = act(client, actor, job["id"], "cancel", **cancel_body(materials_spent=800, refund_amount=200,
                                                                   leftover_handling="Craftsman keeps the ply"))
        assert r.status_code == 200, r.text
        out = r.json()
        assert out["status"] == "cancelled" and out["closed_at"]
        assert out["settlement"]["materials_spent"] == 800 and out["settlement"]["refund_amount"] == 200
        assert out["settlement"]["note"] == "Customer moved to another city"
        assert out["history"][-1]["actor_type"] == who
        assert code(act(client, actor, job["id"], "cancel", **cancel_body())) == "ILLEGAL_TRANSITION"


def test_t21_illegal_moves_and_parties(client, db, admin, sellers, craftsmen):  # noqa: F811
    customer, c, seller, listing, job = pending(client, db, sellers, admin, craftsmen)
    jid = job["id"]
    # materials_pending: no failed order yet, so neither re-source nor cancel.
    assert code(act(client, customer, jid, "cancel", **cancel_body())) == "ILLEGAL_TRANSITION"
    assert code(act(client, customer, jid, "resource")) == "ILLEGAL_TRANSITION"
    assert code(act(client, c, jid, "dispute", reason="Too early")) == "ILLEGAL_TRANSITION"
    assert job_of(client, customer, jid)["actions"] == ["record_handover"]
    stranger = make_actor(client, db, "buyer")
    assert code(act(client, stranger, jid, "ready")) == "NOT_A_PARTY"
    assert code(act(client, admin, jid, "ready")) == "NOT_A_PARTY"
    assert code(act(client, customer, 999999, "ready")) == "NOT_FOUND"
    assert act(client, customer, jid, "payments", kind="advance", amount=5).status_code == 403  # craftsman only


# ---------- T25: a linked order fails during materials_pending ----------

def test_t25_rejected_linked_order_then_re_source(client, db, admin, sellers, craftsmen):  # noqa: F811
    customer, c, seller, listing, job = pending(client, db, sellers, admin, craftsmen)
    jid, [o] = job["id"], job["orders"]
    r = client.post(f"{ORDERS}/{o['id']}/reject", headers=seller.headers, json={"reason": "Sheet was damaged"})
    assert r.status_code == 200, r.text
    assert stock(db, Listing, listing["id"]) == (3, "active")  # released

    j = job_of(client, customer, jid)
    assert j["status"] == "materials_pending" and j["failed_order_ids"] == [o["id"]]
    assert {"resource", "cancel"} <= set(j["actions"])
    assert "resource" not in job_of(client, c, jid)["actions"]
    assert code(act(client, c, jid, "resource")) == "ILLEGAL_TRANSITION"  # the customer decides

    other = sellers()
    ply = cheap(client, db, other, admin, title="Replacement ply", price=450, quantity=2)
    assert code(act(client, customer, jid, "resource", lines=[{"listing_id": ply["id"], "quantity": 3}])) \
        == "ITEM_UNAVAILABLE"
    r = act(client, customer, jid, "resource", lines=[{"listing_id": ply["id"], "quantity": 1}])
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["status"] == "materials_pending" and j["failed_order_ids"] == []
    new = next(x for x in j["orders"] if x["id"] != o["id"])
    assert (new["status"], new["payer_id"], new["buyer_id"], new["items_total"]) == ("placed", c.user_id,
                                                                                     customer.user_id, 450)
    assert stock(db, Listing, ply["id"]) == (1, "active")
    assert j["history"][-1]["from_status"] == j["history"][-1]["to_status"] == "materials_pending"

    assert client.post(f"{ORDERS}/{new['id']}/confirm", headers=other.headers).status_code == 200
    assert job_of(client, customer, jid)["status"] == "in_progress"  # the failed order no longer holds it


def test_t25_expired_linked_order_then_cancel_with_settlement(client, db, admin, sellers, craftsmen):  # noqa: F811
    seller = sellers()
    a = cheap(client, db, seller, admin, title="Ply A", price=300, quantity=2)
    second = sellers()
    b = cheap(client, db, second, admin, title="Ply B", price=200, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]), line(a), line(b))
    job = accept(client, customer, q["id"]).json()["job"]
    by_seller = {o["provider"]["id"]: o for o in job["orders"]}
    expiring, live = by_seller[seller.seller_id], by_seller[second.seller_id]

    set_rows(db, Order, [expiring["id"]], expires_at=long_ago(1))
    from app.services.order_flow import expire_due
    assert expire_due(db) == [expiring["id"]]
    j = job_of(client, customer, job["id"])
    assert j["failed_order_ids"] == [expiring["id"]] and j["status"] == "materials_pending"

    r = act(client, customer, job["id"], "cancel", **cancel_body(reason="Material could not be found"))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "cancelled" and out["settlement"]["note"] == "Material could not be found"
    assert {o["id"]: o["status"] for o in out["orders"]} == {expiring["id"]: "expired", live["id"]: "cancelled"}
    assert stock(db, Listing, a["id"]) == (2, "active") and stock(db, Listing, b["id"]) == (2, "active")


def test_t25_re_source_with_no_lines_starts_the_work(client, db, admin, sellers, craftsmen):  # noqa: F811
    customer, c, seller, listing, job = pending(client, db, sellers, admin, craftsmen)
    client.post(f"{ORDERS}/{job['orders'][0]['id']}/cancel", headers=customer.headers, json={})
    r = act(client, customer, job["id"], "resource", note="The craftsman uses his own ply")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "in_progress"  # nothing left to wait for


def test_t25_re_source_refuses_own_listings(client, db, admin, sellers, craftsmen):  # noqa: F811
    seller_crafter = make_actor(client, db, "seller_craftsman")
    own = cheap(client, db, seller_crafter, admin, title="My own listing", price=100, quantity=5)
    other = sellers()
    ext = cheap(client, db, other, admin, title="External ply", price=100, quantity=1)
    customer = make_actor(client, db, "buyer")
    q = quoted(client, seller_crafter, mixed_request(client, customer, [seller_crafter]), line(ext))
    job = accept(client, customer, q["id"]).json()["job"]
    client.post(f"{ORDERS}/{job['orders'][0]['id']}/reject", headers=other.headers, json={"reason": "Sold out"})
    r = act(client, customer, job["id"], "resource", lines=[{"listing_id": own["id"], "quantity": 1}])
    assert code(r) == "SELF_DEALING"  # the craftsman would buy from themselves
    set_rows(db, Listing, [own["id"]], status="archived")


# ---------- payments and handovers ----------

def test_payments_are_recorded_never_processed(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    r = act(client, c, jid, "payments", kind="advance", amount=1500, note="Cash at the workshop")
    assert r.status_code == 201, r.text
    assert (r.json()["advance_amount"], r.json()["advance_received"], r.json()["paid_total"]) == (1500, True, 1500)
    future = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    assert act(client, c, jid, "payments", kind="other", amount=10, received_at=future).status_code == 422
    assert code(act(client, c, jid, "payments", kind="other", amount=TOTAL)) == "PAYMENT_EXCEEDS_TOTAL"
    assert act(client, c, jid, "payments", kind="final", amount=10).status_code == 422  # final via complete

    act(client, c, jid, "ready")
    assert code(act(client, c, jid, "complete", final_amount=TOTAL)) == "PAYMENT_EXCEEDS_TOTAL"
    r = act(client, c, jid, "complete")
    assert r.json()["paid_total"] == TOTAL
    assert [(p["kind"], p["amount"]) for p in r.json()["payments"]] == [("advance", 1500), ("final", TOTAL - 1500)]
    assert code(act(client, c, jid, "payments", kind="other", amount=1)) == "JOB_RECORD_NOT_ALLOWED"


def test_handovers_follow_the_stage(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    assert act(client, customer, jid, "handovers", kind="material", description="Old teak planks").status_code == 201
    assert code(act(client, c, jid, "handovers", kind="piece", description="Shelf")) == "JOB_RECORD_NOT_ALLOWED"
    act(client, c, jid, "ready")
    assert act(client, c, jid, "handovers", kind="piece", description="Collected by the customer").status_code == 201
    r = act(client, c, jid, "handovers", kind="leftover", description="Offcuts returned to the customer")
    assert r.status_code == 201
    assert [h["kind"] for h in r.json()["handovers"]] == ["material", "piece", "leftover"]
    assert code(act(client, c, jid, "handovers", kind="material", description="More")) == "JOB_RECORD_NOT_ALLOWED"


# ---------- disputes and their windows (C32, C38) ----------

def test_overdue_in_progress_dispute_opens_after_the_agreed_date(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    r = act(client, customer, jid, "dispute", reason="Still not started")
    assert code(r) == "DISPUTE_NOT_YET" and r.json()["error"]["details"]["opens_at"]
    assert code(act(client, c, jid, "dispute", reason="Customer is rude")) == "ILLEGAL_TRANSITION"  # customer only
    shift(db, jid, agreed_date=(datetime.now(UTC) - timedelta(days=3)).date())
    assert "dispute" in job_of(client, customer, jid)["actions"]
    assert act(client, customer, jid, "dispute", reason="Three days late").status_code == 200


def test_craftsman_dispute_from_ready_after_ten_days(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    act(client, c, jid, "ready")
    assert "dispute" in job_of(client, customer, jid)["actions"]  # the customer at any time
    assert code(act(client, c, jid, "dispute", reason="Not collected")) == "DISPUTE_NOT_YET"
    shift(db, jid, ready_at=long_ago(10))
    assert act(client, c, jid, "dispute", reason="Not collected for 10 days").status_code == 200
    assert code(act(client, customer, jid, "dispute", reason="Mine too")) in ("ILLEGAL_TRANSITION", "DISPUTE_EXISTS")


def test_completed_dispute_window(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    act(client, c, jid, "ready")
    act(client, c, jid, "complete")
    shift(db, jid, completed_at=long_ago(3))
    assert code(act(client, customer, jid, "dispute", reason="Cracked")) == "DISPUTE_WINDOW_CLOSED"
    shift(db, jid, completed_at=long_ago(2))
    assert act(client, c, jid, "dispute", reason="Final cash never paid").status_code == 200


def test_suspended_craftsman_can_finish_the_job(client, db, craftsmen):  # noqa: F811
    from app.models import CraftsmanProfile
    customer, c, job = started(client, db, craftsmen)
    set_rows(db, CraftsmanProfile, [c.craftsman_id], status="suspended")
    assert act(client, c, job["id"], "ready").status_code == 200
    assert act(client, c, job["id"], "complete").status_code == 200


# ---------- the job sweep (6.5) with a shifted clock ----------

def test_sweep_stores_request_and_quote_expiry(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b = craftsmen(2)
    rid = send(client, customer, [a, b]).json()["id"]
    q = quote(client, a, rid).json()["invitations"][0]["quote"]
    later = datetime.now(UTC) + timedelta(hours=49)  # b never answered (48 h)
    assert rid in job_flow.sweep(db, later).requests
    db.expire_all()
    invs = {i.craftsman_id: i.status for i in db.scalars(select(RequestInvitation)
                                                          .where(RequestInvitation.request_id == rid))}
    assert invs == {a.craftsman_id: "quoted", b.craftsman_id: "expired"}
    assert db.get(ServiceRequest, rid).status == "open"

    later = datetime.now(UTC) + timedelta(hours=73)  # a's quote lapses (72 h)
    assert rid in job_flow.sweep(db, later).requests
    db.expire_all()
    assert db.get(Quote, q["id"]).status == "expired"
    assert db.get(ServiceRequest, rid).status == "expired"
    assert rid not in job_flow.sweep(db, later).requests  # nothing left to do


def test_sweep_sends_the_ready_reminder_once(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    act(client, c, job["id"], "ready")
    assert job["id"] not in job_flow.sweep(db).reminders
    later = datetime.now(UTC) + timedelta(days=7, minutes=1)
    assert job["id"] in job_flow.sweep(db, later).reminders
    assert job["id"] not in job_flow.sweep(db, later).reminders
    db.expire_all()
    assert db.get(Job, job["id"]).ready_reminder_sent_at is not None
    assert db.get(Job, job["id"]).status == "ready"  # never closed automatically


# ---------- concurrency ----------

def test_confirm_and_cancel_race_leaves_one_consistent_outcome(client, db, admin, sellers, craftsmen):  # noqa: F811
    """A seller confirms the last linked order while the customer cancels the job after
    another order failed. The job lock comes first on both paths, so one waits for the other
    and nothing deadlocks."""
    seller = sellers()
    a = cheap(client, db, seller, admin, title="Race ply A", price=300, quantity=1)
    second = sellers()
    b = cheap(client, db, second, admin, title="Race ply B", price=200, quantity=1)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]), line(a), line(b))
    job = accept(client, customer, q["id"]).json()["job"]
    by_seller = {o["provider"]["id"]: o for o in job["orders"]}
    client.post(f"{ORDERS}/{by_seller[second.seller_id]['id']}/reject", headers=second.headers,
                json={"reason": "Gone"})
    target = by_seller[seller.seller_id]["id"]

    barrier, results = threading.Barrier(2), {}

    def run(name, method, url, headers, body):
        with TestClient(app) as cl:
            barrier.wait()
            results[name] = cl.post(url, headers=headers, json=body).status_code

    threads = [threading.Thread(target=run, args=("confirm", "post", f"{ORDERS}/{target}/confirm",
                                                  seller.headers, None)),
               threading.Thread(target=run, args=("cancel", "post", f"{JOBS}/{job['id']}/cancel",
                                                  customer.headers, cancel_body()))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results["cancel"] == 200  # cancelling is allowed either way (an order had failed)
    db.expire_all()
    final = db.get(Job, job["id"])
    order = db.get(Order, target)
    assert final.status == "cancelled"
    assert order.status in ("cancelled", "confirmed") and results["confirm"] in (200, 409)
    if order.status == "cancelled":
        assert stock(db, Listing, a["id"]) == (1, "active")
