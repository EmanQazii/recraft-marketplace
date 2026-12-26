"""Reviews (phase 21, task 6.7, module 12). Exit check T29: a review only after completion, one
per job or order, no self-review. Plus the craftsman reply, averages on profiles and products
used in ranking, and admin hiding (C41)."""

from sqlalchemy import select

from app.models import AdminLog, CraftsmanProfile, Notification, Product, SellerProfile
from tests.actors import make_actor, skill_category
from tests.helpers import API
from tests.listing_helpers import image_bytes
from tests.test_job_flow import act as job_act
from tests.test_job_flow import started
from tests.test_order_flow import act, placed  # noqa: F401 (fixture)
from tests.test_orders import admin, code, order, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen  # noqa: F401 (fixture)

REVIEWS = f"{API}/reviews"


def ok(r, status=200):
    assert r.status_code == status, r.text
    return r.json()


def review(client, actor, **body):
    return client.post(REVIEWS, headers=actor.headers, json={"rating": 5, **body})


def completed_job(client, db, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    ok(job_act(client, c, job["id"], "ready"))
    ok(job_act(client, c, job["id"], "complete"))
    return customer, c, job["id"]


def product_order(client, db, admin, craftsman=None, title="Review shelf"):  # noqa: F811
    """(craftsman, buyer, product id, order id) for a placed pickup order of a new product."""
    craftsman = craftsman or make_actor(client, db, "craftsman")
    pid = ok(client.post(f"{API}/products", headers=craftsman.headers, json={
        "category_id": skill_category(db, "shelves"), "title": title, "price": 900, "quantity": 1}), 201)["id"]
    client.post(f"{API}/products/{pid}/images", headers=craftsman.headers,
                files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})
    ok(client.post(f"{API}/products/{pid}/submit", headers=craftsman.headers))
    ok(client.post(f"{API}/admin/products/{pid}/approve", headers=admin.headers))
    buyer = make_actor(client, db, "buyer")
    oid = ok(order(client, buyer, product_id=pid), 201)["orders"][0]["id"]
    return craftsman, buyer, pid, oid


def complete_order(client, provider, oid):
    for step in ("confirm", "ready", "complete"):
        ok(act(client, provider, oid, step))


def rating(db, model, row_id) -> tuple[float | None, int]:
    db.expire_all()
    row = db.get(model, row_id)
    return (float(row.rating_avg) if row.rating_avg is not None else None), row.rating_count


# ---------- T29: eligibility ----------

def test_t29_job_review_only_after_completion_once_and_never_own(client, db, admin, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    jid = job["id"]
    assert code(review(client, customer, job_id=jid)) == "REVIEW_NOT_ALLOWED"  # in_progress
    ok(job_act(client, c, jid, "ready"))
    r = review(client, customer, job_id=jid)
    assert code(r) == "REVIEW_NOT_ALLOWED" and r.json()["error"]["details"] == {"status": "ready"}
    ok(job_act(client, c, jid, "complete"))

    assert code(review(client, c, job_id=jid)) == "SELF_DEALING"  # the craftsman on their own job
    assert code(review(client, make_actor(client, db, "buyer"), job_id=jid)) == "NOT_A_PARTY"
    assert code(review(client, admin, job_id=jid)) == "ADMIN_NOT_ALLOWED"
    assert code(review(client, customer, job_id=999999)) == "NOT_FOUND"

    r = ok(review(client, customer, job_id=jid, rating=4, comment="  Solid work, on time  "), 201)
    assert r["rating"] == 4 and r["comment"] == "Solid work, on time" and r["job_id"] == jid
    assert r["craftsman_id"] == c.craftsman_id and r["order_id"] is None and r["reply"] is None
    assert code(review(client, customer, job_id=jid, rating=1)) == "REVIEW_EXISTS"
    assert rating(db, CraftsmanProfile, c.craftsman_id) == (4.0, 1)


def test_t29_disputed_job_cannot_be_reviewed(client, db, craftsmen):  # noqa: F811
    customer, c, jid = completed_job(client, db, craftsmen)
    ok(job_act(client, customer, jid, "dispute", reason="The shelf wobbles"))
    assert code(review(client, customer, job_id=jid)) == "REVIEW_NOT_ALLOWED"


def test_t29_product_order_review_and_product_average(client, db, admin):  # noqa: F811
    craftsman, buyer, pid, oid = product_order(client, db, admin)
    assert code(review(client, buyer, order_id=oid)) == "REVIEW_NOT_ALLOWED"  # placed
    complete_order(client, craftsman, oid)
    assert code(review(client, craftsman, order_id=oid)) == "SELF_DEALING"
    assert code(review(client, make_actor(client, db, "buyer"), order_id=oid)) == "NOT_A_PARTY"

    r = ok(review(client, buyer, order_id=oid, rating=3), 201)
    assert r["product_id"] == pid and r["product_title"] == "Review shelf" and r["job_id"] is None
    assert code(review(client, buyer, order_id=oid)) == "REVIEW_EXISTS"
    assert rating(db, Product, pid) == (3.0, 1)
    assert rating(db, CraftsmanProfile, craftsman.craftsman_id) == (3.0, 1)


def test_material_orders_review_the_seller(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(quantity=2)
    for step in ("confirm", "ready"):
        ok(act(client, seller, o["id"], step))
    assert code(review(client, buyer, order_id=o["id"])) == "REVIEW_NOT_ALLOWED"  # not completed yet
    assert "received" in ok(client.get(f"{API}/orders/{o['id']}", headers=buyer.headers))["actions"]
    assert ok(act(client, buyer, o["id"], "received"))["status"] == "completed"  # the buyer has the items

    prompt = ok(client.get(f"{REVIEWS}/to-write", headers=buyer.headers))
    assert [(p["kind"], p["order_id"], p["seller_id"], p["craftsman_id"]) for p in prompt] == [
        ("order", o["id"], seller.seller_id, None)]
    assert prompt[0]["provider_name"] == "Leftover Ply Co"
    assert code(review(client, seller, order_id=o["id"])) == "SELF_DEALING"

    r = ok(review(client, buyer, order_id=o["id"], rating=4, comment="Clean sheets, as described"), 201)
    assert r["seller_id"] == seller.seller_id and r["craftsman_id"] is None and r["product_id"] is None
    assert r["item_title"] == "Cheap test ply"
    assert rating(db, SellerProfile, seller.seller_id) == (4.0, 1)
    assert code(review(client, buyer, order_id=o["id"])) == "REVIEW_EXISTS"
    assert ok(client.get(f"{REVIEWS}/to-write", headers=buyer.headers)) == []
    note = db.scalars(select(Notification).where(Notification.user_id == seller.user_id,
                                                 Notification.type == "review.received")).one()
    assert note.chip == "selling" and note.payload["seller_id"] == seller.seller_id

    public = ok(client.get(f"{API}/sellers/{seller.seller_id}/reviews"))
    assert [x["id"] for x in public["items"]] == [r["id"]] and public["summary"] == {"rating_avg": 4.0,
                                                                                    "rating_count": 1}
    card = ok(client.get(f"{API}/listings/{listing['id']}"))["seller"]
    assert (card["rating_avg"], card["rating_count"]) == (4.0, 1)

    reply = f"{REVIEWS}/{r['id']}/reply"
    assert code(client.post(reply, headers=buyer.headers, json={"reply": "Me too"})) == "NOT_OWNER"
    assert ok(client.post(reply, headers=seller.headers, json={"reply": "Thank you"}))["reply"] == "Thank you"

    ok(client.post(f"{API}/admin/reviews/{r['id']}/hide", headers=admin.headers, json={"reason": "Test"}))
    assert rating(db, SellerProfile, seller.seller_id) == (None, 0)
    assert [x["id"] for x in ok(client.get(f"{API}/admin/reviews", headers=admin.headers,
                                           params={"seller_id": seller.seller_id}))["items"]] == [r["id"]]


def test_review_body_is_validated(client, db):
    buyer = make_actor(client, db, "buyer")
    assert review(client, buyer).status_code == 422  # neither subject
    assert review(client, buyer, job_id=1, order_id=1).status_code == 422  # both
    assert review(client, buyer, job_id=1, rating=6).status_code == 422
    assert review(client, buyer, job_id=1, rating=0).status_code == 422
    assert client.post(REVIEWS, json={"job_id": 1, "rating": 5}).status_code == 401


# ---------- averages, reply, public lists ----------

def test_average_covers_jobs_and_products_and_feeds_the_directory(client, db, admin, craftsmen):  # noqa: F811
    customer, c, jid = completed_job(client, db, craftsmen)
    ok(review(client, customer, job_id=jid, rating=5), 201)
    _, buyer, pid, oid = product_order(client, db, admin, craftsman=c)
    complete_order(client, c, oid)
    ok(review(client, buyer, order_id=oid, rating=2), 201)

    assert rating(db, CraftsmanProfile, c.craftsman_id) == (3.5, 2)
    assert rating(db, Product, pid) == (2.0, 1)  # only its own order's review
    profile = ok(client.get(f"{API}/craftsmen/{c.craftsman_id}"))
    assert profile["rating_avg"] == 3.5 and profile["rating_count"] == 2

    page = ok(client.get(f"{API}/craftsmen/{c.craftsman_id}/reviews"))
    assert [x["rating"] for x in page["items"]] == [2, 5]  # newest first
    assert page["total"] == 2 and page["summary"] == {"rating_avg": 3.5, "rating_count": 2}
    assert " " not in page["items"][0]["reviewer_name"]  # first name only
    assert [x["rating"] for x in ok(client.get(f"{API}/products/{pid}/reviews"))["items"]] == [2]
    assert client.get(f"{API}/craftsmen/999999/reviews").status_code == 404


def test_craftsman_replies_once_and_the_reviewer_is_told(client, db, craftsmen):  # noqa: F811
    customer, c, jid = completed_job(client, db, craftsmen)
    rid = ok(review(client, customer, job_id=jid, rating=4), 201)["id"]
    note = db.scalars(select(Notification).where(Notification.user_id == c.user_id,
                                                 Notification.type == "review.received")).one()
    assert note.chip == "crafting" and note.payload["review_id"] == rid

    other = make_actor(client, db, "craftsman")
    reply = f"{REVIEWS}/{rid}/reply"
    assert code(client.post(reply, headers=other.headers, json={"reply": "Thanks"})) == "NOT_OWNER"
    assert code(client.post(reply, headers=customer.headers, json={"reply": "Thanks"})) == "NOT_OWNER"
    assert client.post(reply, headers=c.headers, json={"reply": "   "}).status_code == 422
    r = ok(client.post(reply, headers=c.headers, json={"reply": "Thank you, enjoy the shelf"}))
    assert r["reply"] == "Thank you, enjoy the shelf" and r["replied_at"]
    assert code(client.post(reply, headers=c.headers, json={"reply": "Again"})) == "REPLY_EXISTS"
    db.expire_all()
    assert db.scalars(select(Notification.chip).where(Notification.user_id == customer.user_id,
                                                      Notification.type == "review.replied")).all() == ["buying"]


def test_to_write_lists_completed_work_until_reviewed(client, db, admin, craftsmen):  # noqa: F811
    customer, c, jid = completed_job(client, db, craftsmen)
    todo = ok(client.get(f"{REVIEWS}/to-write", headers=customer.headers))
    assert [(t["kind"], t["job_id"]) for t in todo] == [("job", jid)]
    assert todo[0]["craftsman_id"] == c.craftsman_id and todo[0]["title"]
    ok(review(client, customer, job_id=jid), 201)
    assert ok(client.get(f"{REVIEWS}/to-write", headers=customer.headers)) == []

    craftsman, buyer, _, oid = product_order(client, db, admin, title="To-write shelf")
    assert ok(client.get(f"{REVIEWS}/to-write", headers=buyer.headers)) == []  # not completed yet
    complete_order(client, craftsman, oid)
    todo = ok(client.get(f"{REVIEWS}/to-write", headers=buyer.headers))
    assert [(t["kind"], t["order_id"], t["title"]) for t in todo] == [("order", oid, "To-write shelf")]


# ---------- admin hiding (C41) ----------

def test_admin_hides_and_shows_a_review_again(client, db, admin, craftsmen):  # noqa: F811
    customer, c, jid = completed_job(client, db, craftsmen)
    rid = ok(review(client, customer, job_id=jid, rating=1, comment="Abusive words"), 201)["id"]
    hide = f"{API}/admin/reviews/{rid}/hide"
    assert client.post(hide, headers=admin.headers, json={}).status_code == 422  # reason needed
    r = ok(client.post(hide, headers=admin.headers, json={"reason": "Abusive language"}))
    assert r["is_removed"] and r["reviewer_id"] == customer.user_id
    assert code(client.post(hide, headers=admin.headers, json={"reason": "Again"})) == "ILLEGAL_TRANSITION"

    assert rating(db, CraftsmanProfile, c.craftsman_id) == (None, 0)
    assert ok(client.get(f"{API}/craftsmen/{c.craftsman_id}/reviews"))["total"] == 0
    assert code(client.post(f"{REVIEWS}/{rid}/reply", headers=c.headers, json={"reply": "Hi"})) == "NOT_FOUND"
    assert code(review(client, customer, job_id=jid)) == "REVIEW_EXISTS"  # hidden still counts as the one
    hidden = ok(client.get(f"{API}/admin/reviews", headers=admin.headers,
                           params={"hidden": True, "craftsman_id": c.craftsman_id}))
    assert [x["id"] for x in hidden["items"]] == [rid]

    ok(client.post(f"{API}/admin/reviews/{rid}/unhide", headers=admin.headers))
    assert rating(db, CraftsmanProfile, c.craftsman_id) == (1.0, 1)
    db.expire_all()
    logs = db.scalars(select(AdminLog.action).where(AdminLog.entity_type == "review", AdminLog.entity_id == rid)
                      .order_by(AdminLog.id)).all()
    assert logs == ["review.hide", "review.unhide"]
    told = db.scalars(select(Notification.type).where(Notification.user_id == customer.user_id,
                                                      Notification.type.like("review.%"))
                      .order_by(Notification.id)).all()
    assert told == ["review.hide", "review.unhide"]
