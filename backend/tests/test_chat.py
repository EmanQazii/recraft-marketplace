"""Chat (phase 21, task 6.8, module 13). Exit check T31: phone numbers in chat are masked before
an order is confirmed or a quote is accepted, and visible after; two users exchange messages.
Plus threads per item, polling with after=, read times and unread counts (D5)."""

import pytest
from sqlalchemy import select, update

from app.models import Listing, Message
from app.schemas.chat import PHONE_MASK
from app.services.chat import mask_phones
from tests.actors import make_actor
from tests.helpers import API
from tests.test_jobs import accept
from tests.test_order_flow import act, placed  # noqa: F401 (fixture)
from tests.test_orders import admin, code, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen, quote, send  # noqa: F401 (fixtures)

CONV = f"{API}/conversations"
NUMBER = "Call me on 0300-1234567 after Asr"
MASKED = f"Call me on {PHONE_MASK} after Asr"


def ok(r, status=200):
    assert r.status_code == status, r.text
    return r.json()


def open_(client, actor, kind, cid, **extra):
    return client.post(CONV, headers=actor.headers, json={"context_type": kind, "context_id": cid, **extra})


def say(client, actor, conv_id, body):
    return ok(client.post(f"{CONV}/{conv_id}/messages", headers=actor.headers, json={"body": body}), 201)


def thread(client, actor, conv_id, **params):
    return ok(client.get(f"{CONV}/{conv_id}/messages", headers=actor.headers, params=params))


# ---------- masking ----------

@pytest.mark.parametrize("number", [
    "03001234567", "0300-1234567", "0300 123 4567", "+923001234567", "+92 300 1234567", "+92-300-123-4567",
    "0300.123.4567", "(042) 3512 3456", "92 300 1234567",
])
def test_phone_formats_are_masked(number):
    assert mask_phones(f"my number {number}, thanks") == f"my number {PHONE_MASK}, thanks"


@pytest.mark.parametrize("text", [
    "Rs 1,200 for the sheet", "1220 x 610 x 18 mm", "Order #123456", "Can you do 2500?", "Pickup at 5:30 pm",
    "Ready on 12-12-2026",
])
def test_ordinary_numbers_are_kept(text):
    assert mask_phones(text) == text


# ---------- T31: order context ----------

def test_t31_order_thread_masks_until_confirmed(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    r = open_(client, buyer, "order", o["id"])
    conv = ok(r, 201)
    assert conv["context_label"] == f"Order #{o['id']}" and conv["other"]["user_id"] == seller.user_id
    assert conv["other"]["name"] == "Leftover Ply Co"  # the shop name, not the person's
    assert conv["other"]["role"] == "seller"
    assert not conv["phone_visible"] and conv["phone_note"]
    assert ok(open_(client, buyer, "order", o["id"]))["id"] == conv["id"]  # 200, same thread
    seller_side = ok(open_(client, seller, "order", o["id"]))
    assert seller_side["id"] == conv["id"] and seller_side["other"]["role"] == "buyer"  # the other side joins it
    assert code(open_(client, make_actor(client, db, "buyer"), "order", o["id"])) == "NOT_A_PARTY"
    assert code(open_(client, admin, "order", o["id"])) == "ADMIN_NOT_ALLOWED"
    assert code(open_(client, buyer, "order", 999999)) == "NOT_FOUND"

    first = say(client, buyer, conv["id"], NUMBER)
    assert first["body"] == MASKED and first["mine"]
    assert db.scalar(select(Message.body).where(Message.id == first["id"])) == MASKED  # masked before storage

    ok(act(client, seller, o["id"], "confirm"))
    assert ok(client.get(f"{CONV}/{conv['id']}", headers=buyer.headers))["phone_visible"]
    second = say(client, seller, conv["id"], "Mine is +92 321 7654321")
    assert second["body"] == "Mine is +92 321 7654321"
    bodies = [m["body"] for m in thread(client, buyer, conv["id"])]
    assert bodies == [MASKED, "Mine is +92 321 7654321"]  # the earlier message stays masked


def test_t31_listing_thread_unmasks_once_the_pair_has_a_confirmed_order(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(quantity=2)
    conv = ok(open_(client, buyer, "listing", listing["id"]), 201)
    assert conv["context_label"] == listing["title"]
    assert code(open_(client, seller, "listing", listing["id"])) == "CHAT_NOT_AVAILABLE"  # own listing
    assert say(client, buyer, conv["id"], NUMBER)["body"] == MASKED

    ok(act(client, seller, o["id"], "confirm"))  # an order between these two, about the same listing
    assert say(client, buyer, conv["id"], NUMBER)["body"] == NUMBER

    stranger = make_actor(client, db, "buyer")
    other = ok(open_(client, stranger, "listing", listing["id"]), 201)
    assert other["id"] != conv["id"]  # one thread per pair
    assert say(client, stranger, other["id"], NUMBER)["body"] == MASKED  # no order between them


def test_new_threads_need_an_active_item_but_old_ones_reopen(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, _ = placed(quantity=2)
    conv = ok(open_(client, buyer, "listing", listing["id"]), 201)
    db.execute(update(Listing).where(Listing.id == listing["id"]).values(status="archived"))
    db.commit()
    assert ok(open_(client, buyer, "listing", listing["id"]))["id"] == conv["id"]
    r = open_(client, make_actor(client, db, "buyer"), "listing", listing["id"])
    assert code(r) == "CHAT_NOT_AVAILABLE" and r.json()["error"]["details"] == {"reason": "item_not_active"}


# ---------- T31: request and job context ----------

def test_t31_request_thread_masks_until_the_quote_is_accepted(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b = craftsmen(2)
    rid = ok(send(client, customer, [a, b]), 201)["id"]
    assert code(open_(client, customer, "request", rid)) == "CHAT_NOT_AVAILABLE"  # which craftsman?
    stranger = make_actor(client, db, "craftsman")
    assert code(open_(client, customer, "request", rid, craftsman_id=stranger.craftsman_id)) == "CHAT_NOT_AVAILABLE"
    assert code(open_(client, stranger, "request", rid)) == "NOT_A_PARTY"

    conv = ok(open_(client, customer, "request", rid, craftsman_id=a.craftsman_id), 201)
    assert ok(open_(client, a, "request", rid))["id"] == conv["id"]
    b_conv = ok(open_(client, b, "request", rid), 201)
    assert b_conv["id"] != conv["id"]  # each invited craftsman has a separate thread
    assert conv["other"]["name"] == "Ustad Workshop" and conv["context_label"].startswith("Request: ")
    assert conv["other"]["role"] == "craftsman" and b_conv["other"]["role"] == "buyer"

    assert say(client, a, conv["id"], NUMBER)["body"] == MASKED
    q = ok(quote(client, a, rid), 201)
    assert say(client, customer, conv["id"], NUMBER)["body"] == MASKED  # quoted, not accepted
    job = ok(accept(client, customer, q["invitations"][0]["quote"]["id"]))["job"]
    assert say(client, a, conv["id"], NUMBER)["body"] == NUMBER  # accepted: visible
    assert say(client, b, b_conv["id"], NUMBER)["body"] == MASKED  # b was not chosen

    job_conv = ok(open_(client, a, "job", job["id"]), 201)
    assert job_conv["phone_visible"] and job_conv["context_label"].startswith(f"Job #{job['id']}")
    assert code(open_(client, b, "job", job["id"])) == "NOT_A_PARTY"


# ---------- polling, read times, unread counts ----------

def test_two_users_exchange_messages_with_polling_and_read_times(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    cid = ok(open_(client, buyer, "order", o["id"]), 201)["id"]
    ids = [say(client, buyer, cid, f"Message {i}")["id"] for i in range(3)]
    reply = say(client, seller, cid, "Got it")

    assert [m["id"] for m in thread(client, seller, cid)] == [*ids, reply["id"]]  # oldest first
    assert [m["body"] for m in thread(client, seller, cid, after=ids[1])] == ["Message 2", "Got it"]
    assert thread(client, seller, cid, after=reply["id"]) == []  # nothing new
    assert [m["id"] for m in thread(client, seller, cid, limit=2)] == [ids[2], reply["id"]]  # newest two
    assert [m["id"] for m in thread(client, seller, cid, before=ids[2], limit=1)] == [ids[1]]
    assert [m["mine"] for m in thread(client, seller, cid)] == [False, False, False, True]

    assert ok(client.get(f"{CONV}/unread-count", headers=seller.headers)) == {"total": 3, "conversations": 1}
    listed = ok(client.get(CONV, headers=seller.headers))
    assert [(c["id"], c["unread"]) for c in listed["items"]] == [(cid, 3)]
    assert listed["items"][0]["last_message"]["body"] == "Got it"
    assert ok(client.get(CONV, headers=buyer.headers))["items"][0]["unread"] == 1

    assert ok(client.post(f"{CONV}/{cid}/read", headers=seller.headers)) == {"updated": 3}
    assert ok(client.post(f"{CONV}/{cid}/read", headers=seller.headers)) == {"updated": 0}
    assert ok(client.get(f"{CONV}/unread-count", headers=seller.headers)) == {"total": 0, "conversations": 0}
    mine = thread(client, buyer, cid)
    assert all(m["read_at"] for m in mine[:3]) and mine[3]["read_at"] is None  # buyer has not read the reply

    by_item = ok(client.get(CONV, headers=buyer.headers, params={"context_type": "order", "context_id": o["id"]}))
    assert [c["id"] for c in by_item["items"]] == [cid]


def test_outsiders_cannot_read_or_post(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    cid = ok(open_(client, buyer, "order", o["id"]), 201)["id"]
    outsider = make_actor(client, db, "buyer")
    assert client.get(f"{CONV}/{cid}", headers=outsider.headers).status_code == 404
    assert client.get(f"{CONV}/{cid}/messages", headers=outsider.headers).status_code == 404
    assert client.post(f"{CONV}/{cid}/messages", headers=outsider.headers, json={"body": "hi"}).status_code == 404
    assert client.post(f"{CONV}/{cid}/read", headers=outsider.headers).status_code == 404
    assert client.post(f"{CONV}/{cid}/messages", headers=buyer.headers, json={"body": "   "}).status_code == 422
    assert client.post(f"{CONV}/{cid}/messages", headers=buyer.headers, json={"body": "x" * 2001}).status_code == 422
    assert client.get(CONV).status_code == 401


def test_admin_reads_threads_as_evidence(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    cid = ok(open_(client, buyer, "order", o["id"]), 201)["id"]
    say(client, buyer, cid, NUMBER)
    found = ok(client.get(f"{API}/admin/conversations", headers=admin.headers,
                          params={"context_type": "order", "context_id": o["id"]}))
    assert [c["id"] for c in found["items"]] == [cid]
    assert {p["user_id"] for p in found["items"][0]["participants"]} == {buyer.user_id, seller.user_id}
    assert found["items"][0]["message_count"] == 1
    msgs = ok(client.get(f"{API}/admin/conversations/{cid}/messages", headers=admin.headers))
    assert [m["body"] for m in msgs] == [MASKED]  # the admin never sees a masked number either
