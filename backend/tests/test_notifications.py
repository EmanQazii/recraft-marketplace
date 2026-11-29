"""Notifications (phase 20, task 6.6, module 14). Exit check: each event creates exactly one
notification for each person it concerns, never for the person who acted, in the same
transaction as the change (an expiry is notified when it is stored, once; a refused action
notifies nobody). Plus the list, unread counts per chip and mark read."""

from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select

from app.models import Dispute, Notification, Order, Quote, RequestInvitation
from app.services import job_flow, order_flow
from tests.actors import make_actor
from tests.helpers import API
from tests.test_job_flow import act as job_act
from tests.test_job_flow import pending, shift, started
from tests.test_jobs import accept
from tests.test_order_flow import act, placed, set_order  # noqa: F401 (fixture)
from tests.test_orders import admin, cheap, code, sellers  # noqa: F401 (fixtures)
from tests.test_requests import REQUESTS, craftsmen, quote, send, set_rows, view  # noqa: F401 (fixtures)

NOTES = f"{API}/notifications"


class Inbox:
    """Notifications created after the watermark, as (user id, type, chip)."""

    def __init__(self, db):
        self.db = db
        self.mark()

    def mark(self):
        self.db.expire_all()
        self.since = self.db.scalar(select(func.coalesce(func.max(Notification.id), 0)))

    def new(self, *actors) -> Counter:
        """actors narrows to these users: a sweep also handles rows left by other tests."""
        self.db.expire_all()
        stmt = select(Notification.user_id, Notification.type, Notification.chip).where(Notification.id > self.since)
        if actors:
            stmt = stmt.where(Notification.user_id.in_([a.user_id for a in actors]))
        rows = self.db.execute(stmt)
        out = Counter(tuple(r) for r in rows)
        self.mark()
        return out


def ok(r, status=200):
    assert r.status_code == status, r.text
    return r.json()


def now_plus(**kw) -> datetime:
    return datetime.now(UTC) + timedelta(**kw)


# ---------- orders ----------

def test_order_events_tell_the_other_party_once(client, db, admin, placed):  # noqa: F811
    inbox = Inbox(db)
    seller, buyer, _, o = placed()
    assert inbox.new() == Counter({(seller.user_id, "listing.approve", "selling"): 1,
                                   (seller.user_id, "order.placed", "selling"): 1})

    ok(act(client, seller, o["id"], "confirm"))
    assert inbox.new() == Counter({(buyer.user_id, "order.confirmed", "buying"): 1})
    ok(act(client, seller, o["id"], "ready"))
    assert inbox.new() == Counter({(buyer.user_id, "order.ready", "buying"): 1})
    ok(act(client, seller, o["id"], "complete"))
    assert inbox.new() == Counter({(buyer.user_id, "order.completed", "buying"): 1})

    ok(act(client, buyer, o["id"], "dispute", reason="Sheet was cracked"))
    assert inbox.new() == Counter({(seller.user_id, "order.disputed", "selling"): 1})
    did = db.scalar(select(Dispute.id).where(Dispute.order_id == o["id"]))
    ok(client.post(f"{API}/admin/disputes/{did}/resolve", headers=admin.headers,
                   json={"outcome": "settled", "note": "Partial refund agreed in person"}))
    assert inbox.new() == Counter({(buyer.user_id, "order.dispute_resolved", "buying"): 1,
                                   (seller.user_id, "order.dispute_resolved", "selling"): 1})

    note = db.scalars(select(Notification).where(Notification.user_id == buyer.user_id,
                                                 Notification.type == "order.dispute_resolved")).one()
    assert note.body == "Partial refund agreed in person"
    assert note.payload == {"order_id": o["id"], "from": "disputed", "to": "settled", "job_id": None}


def test_a_refused_action_notifies_nobody(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    inbox = Inbox(db)
    assert act(client, seller, o["id"], "complete").status_code == 409  # placed -> completed
    assert act(client, buyer, o["id"], "accept-fee").status_code == 409
    assert inbox.new() == Counter()


def test_expiry_tells_both_parties_once(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    inbox = Inbox(db)
    set_order(db, o["id"], expires_at=now_plus(minutes=-1))
    assert o["id"] in order_flow.expire_due(db)
    assert order_flow.expire_due(db) == []
    assert act(client, buyer, o["id"], "cancel").status_code == 409  # already expired: no second notice
    assert inbox.new() == Counter({(buyer.user_id, "order.expired", "buying"): 1,
                                   (seller.user_id, "order.expired", "selling"): 1})


def test_lazy_expiry_on_an_action_is_notified_with_it(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    inbox = Inbox(db)
    set_order(db, o["id"], expires_at=now_plus(minutes=-1))
    assert code(act(client, seller, o["id"], "confirm")) == "ORDER_EXPIRED"
    assert inbox.new() == Counter({(buyer.user_id, "order.expired", "buying"): 1,
                                   (seller.user_id, "order.expired", "selling"): 1})
    assert order_flow.expire_due(db) == []


# ---------- requests and quotes ----------

def test_request_and_quote_events(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b, c = craftsmen(3)
    inbox = Inbox(db)
    req = ok(send(client, customer, [a, b, c]), 201)
    assert inbox.new() == Counter({(x.user_id, "request.received", "crafting"): 1 for x in (a, b, c)})

    ok(client.post(f"{REQUESTS}/{req['id']}/decline", headers=a.headers, json={"reason": "Fully booked"}))
    assert inbox.new() == Counter({(customer.user_id, "request.declined", "buying"): 1})
    ok(quote(client, b, req["id"]), 201)
    assert inbox.new() == Counter({(customer.user_id, "quote.received", "buying"): 1})
    out = ok(quote(client, b, req["id"], labour_fee=2000), 201)
    assert inbox.new() == Counter({(customer.user_id, "quote.revised", "buying"): 1})

    # Quote about to expire: the customer is reminded once.
    qid = next(i for i in out["invitations"] if i["craftsman"]["id"] == b.craftsman_id)["quote"]["id"]
    set_rows(db, Quote, [qid], valid_until=now_plus(hours=2))
    assert qid in job_flow.sweep(db).quote_reminders
    assert qid not in job_flow.sweep(db).quote_reminders
    assert inbox.new(customer, a, b, c) == Counter({(customer.user_id, "quote.expiring", "buying"): 1})

    ok(accept(client, customer, qid))
    assert inbox.new() == Counter({(b.user_id, "quote.accepted", "crafting"): 1,
                                   (c.user_id, "request.closed", "crafting"): 1})


def test_cancelled_request_tells_the_live_invitees(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b = craftsmen(2)
    req = ok(send(client, customer, [a, b]), 201)
    ok(client.post(f"{REQUESTS}/{req['id']}/decline", headers=a.headers))
    inbox = Inbox(db)
    ok(client.post(f"{REQUESTS}/{req['id']}/cancel", headers=customer.headers))
    assert inbox.new() == Counter({(b.user_id, "request.cancelled", "crafting"): 1})


def test_expiries_are_notified_once_when_stored(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b = craftsmen(2)
    req = ok(send(client, customer, [a, b]), 201)
    out = ok(quote(client, b, req["id"]), 201)
    qid = next(i for i in out["invitations"] if i["craftsman"]["id"] == b.craftsman_id)["quote"]["id"]
    inbox = Inbox(db)
    set_rows(db, RequestInvitation, [i["id"] for i in req["invitations"]], expires_at=now_plus(minutes=-1))
    set_rows(db, Quote, [qid], valid_until=now_plus(minutes=-1))

    assert view(client, customer, req["id"])["status"] == "expired"  # a read only shows expiry
    assert inbox.new() == Counter()
    assert req["id"] in job_flow.sweep(db).requests
    assert req["id"] not in job_flow.sweep(db).requests
    assert inbox.new(customer, a, b) == Counter({
        (customer.user_id, "request.no_response", "buying"): 1, (a.user_id, "request.expired", "crafting"): 1,
        (customer.user_id, "quote.expired", "buying"): 1, (b.user_id, "quote.expired", "crafting"): 1})
    assert view(client, customer, req["id"])["status"] == "expired"


# ---------- jobs ----------

def test_job_events(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    inbox = Inbox(db)
    ok(job_act(client, c, jid, "payments", kind="advance", amount=1000), 201)
    assert inbox.new() == Counter({(customer.user_id, "job.payment_recorded", "buying"): 1})
    ok(job_act(client, customer, jid, "handovers", kind="material", description="Two pine boards"), 201)
    assert inbox.new() == Counter({(c.user_id, "job.handover_recorded", "crafting"): 1})
    ok(job_act(client, c, jid, "ready"))
    assert inbox.new() == Counter({(customer.user_id, "job.ready", "buying"): 1})
    assert job_act(client, customer, jid, "complete").status_code == 409
    assert inbox.new() == Counter()

    shift(db, jid, ready_at=now_plus(days=-8))
    assert jid in job_flow.sweep(db).reminders
    assert jid not in job_flow.sweep(db).reminders
    assert inbox.new(customer, c) == Counter({(customer.user_id, "job.ready_reminder", "buying"): 1,
                                   (c.user_id, "job.ready_reminder", "crafting"): 1})

    ok(job_act(client, c, jid, "complete"))
    assert inbox.new() == Counter({(customer.user_id, "job.completed", "buying"): 1})
    note = db.scalars(select(Notification).where(Notification.user_id == customer.user_id,
                                                 Notification.type == "job.completed")).one()
    assert note.body == "Final payment Rs 2,850 received"  # 3,850 agreed less the 1,000 advance


def test_linked_order_confirmation_starts_the_job_for_both(client, db, admin, sellers, craftsmen):  # noqa: F811
    inbox = Inbox(db)
    customer, c, seller, _, job = pending(client, db, sellers, admin, craftsmen)
    got = inbox.new()
    assert got[(seller.user_id, "order.placed", "selling")] == 1  # the linked material order
    assert got[(c.user_id, "quote.accepted", "crafting")] == 1
    assert not any(t.startswith("job.") for _, t, _ in got)  # leaving accepted is part of acceptance

    [o] = job["orders"]
    buyer_id = db.scalar(select(Order.buyer_id).where(Order.id == o["id"]))
    ok(act(client, seller, o["id"], "confirm"))
    assert inbox.new() == Counter({(buyer_id, "order.confirmed", "buying"): 1,
                                   (customer.user_id, "job.in_progress", "buying"): 1,
                                   (c.user_id, "job.in_progress", "crafting"): 1})


def test_job_cancel_tells_the_other_party_and_the_seller(client, db, admin, sellers, craftsmen):  # noqa: F811
    customer, c, seller, _, job = pending(client, db, sellers, admin, craftsmen)
    [o] = job["orders"]
    ok(act(client, seller, o["id"], "reject", reason="Out of stock"))
    inbox = Inbox(db)
    ok(job_act(client, customer, job["id"], "cancel", reason="Material gone", materials_spent=0, refund_amount=0))
    assert inbox.new() == Counter({(c.user_id, "job.cancelled", "crafting"): 1})


# ---------- moderation ----------

def test_moderation_tells_the_owner(client, db, admin, sellers):  # noqa: F811
    inbox = Inbox(db)
    seller = sellers()
    cheap(client, db, seller, admin)
    assert inbox.new()[(seller.user_id, "listing.approve", "selling")] == 1

    pid = seller.seller_id
    ok(client.post(f"{API}/admin/profiles/seller/{pid}/suspend", headers=admin.headers,
                   json={"reason": "Repeated no-shows"}))
    ok(client.post(f"{API}/admin/profiles/seller/{pid}/unsuspend", headers=admin.headers))
    assert inbox.new() == Counter({(seller.user_id, "profile.suspend", "general"): 1,
                                   (seller.user_id, "profile.unsuspend", "general"): 1})
    assert client.post(f"{API}/admin/profiles/seller/{pid}/unsuspend", headers=admin.headers).status_code == 409
    assert inbox.new() == Counter()


# ---------- the API ----------

def test_list_counts_and_read(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    ok(act(client, seller, o["id"], "confirm"))
    ok(act(client, seller, o["id"], "ready"))

    counts = ok(client.get(f"{NOTES}/unread-counts", headers=buyer.headers))
    assert counts == {"total": 2, "chips": {"buying": 2, "selling": 0, "crafting": 0, "general": 0}}
    page = ok(client.get(NOTES, headers=buyer.headers))
    assert page["total"] == 2 and [n["type"] for n in page["items"]] == ["order.ready", "order.confirmed"]
    first = page["items"][0]
    assert first["chip"] == "buying" and first["payload"]["order_id"] == o["id"] and first["read_at"] is None
    assert ok(client.get(NOTES, headers=buyer.headers, params={"chip": "selling"}))["total"] == 0

    read = ok(client.post(f"{NOTES}/{first['id']}/read", headers=buyer.headers))
    again = ok(client.post(f"{NOTES}/{first['id']}/read", headers=buyer.headers))
    assert read["read_at"]
    assert datetime.fromisoformat(again["read_at"]) == datetime.fromisoformat(read["read_at"])  # first kept
    assert ok(client.get(NOTES, headers=buyer.headers, params={"unread": True}))["total"] == 1
    assert ok(client.get(f"{NOTES}/unread-counts", headers=buyer.headers))["total"] == 1

    # Someone else's notification is 404, and nothing changes.
    r = client.post(f"{NOTES}/{first['id']}/read", headers=seller.headers)
    assert r.status_code == 404 and code(r) == "NOT_FOUND"
    seller_note = ok(client.get(NOTES, headers=seller.headers))["items"][0]
    assert client.post(f"{NOTES}/{seller_note['id']}/read", headers=buyer.headers).status_code == 404
    assert client.get(NOTES, headers=seller.headers).json()["items"][0]["read_at"] is None

    assert ok(client.post(f"{NOTES}/read-all", headers=buyer.headers, params={"chip": "selling"})) == {"updated": 0}
    assert ok(client.post(f"{NOTES}/read-all", headers=buyer.headers)) == {"updated": 1}
    assert ok(client.get(f"{NOTES}/unread-counts", headers=buyer.headers))["total"] == 0
    assert client.get(NOTES, params={"chip": "nope"}, headers=buyer.headers).status_code == 422
    assert client.get(NOTES).status_code == 401


def test_racing_sweeps_notify_an_expiry_once(client, db, placed):  # noqa: F811
    import threading

    from app.db.session import SessionLocal

    seller, buyer, _, o = placed()
    inbox = Inbox(db)
    set_order(db, o["id"], expires_at=now_plus(minutes=-1))
    barrier = threading.Barrier(3)

    def worker():
        s = SessionLocal()
        try:
            barrier.wait()
            order_flow.expire_due(s)
        finally:
            s.close()

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert inbox.new(seller, buyer) == Counter({(buyer.user_id, "order.expired", "buying"): 1,
                                                (seller.user_id, "order.expired", "selling"): 1})
