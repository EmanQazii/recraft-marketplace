"""Public jobs: a request posted to the job board instead of invited craftsmen. Craftsmen
within open_job_radius_km of the delivery pin see it and quote; a first quote creates their
invitation; the board closes after open_job_days or open_job_max_quotes quotes."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.core.geo import Pin, to_point
from app.models import CraftsmanProfile, Notification, ServiceRequest, SystemSetting
from app.services.job_flow import expire_requests
from tests.actors import make_actor
from tests.test_jobs import QUOTES
from tests.test_orders import NEAR, code
from tests.test_requests import CUSTOM, REQUESTS, craftsmen, quote, view  # noqa: F401 (fixture)

FAR = Pin(lat=24.8607, lng=67.0011)  # Karachi, about 750 km from the Multan pins


def post_job(client, customer, **over):
    body = {**CUSTOM, "visibility": "open", "delivery_location": NEAR, **over}
    return client.post(REQUESTS, headers=customer.headers, json=body)


def board(client, craftsman) -> list[dict]:
    r = client.get(f"{REQUESTS}/open-jobs", headers=craftsman.headers, params={"limit": 100})
    assert r.status_code == 200, r.text
    return r.json()["items"]


def on_board(client, craftsman, rid) -> bool:
    return any(j["id"] == rid for j in board(client, craftsman))


def set_setting(db, key, value):
    db.execute(update(SystemSetting).where(SystemSetting.key == key).values(value=value))
    db.commit()


def test_public_job_is_on_the_board_of_nearby_craftsmen_only(client, db, craftsmen, monkeypatch):  # noqa: F811
    # Craftsmen left by earlier tests share the same pin and, being older, win the tie for
    # the NOTIFY_NEARBY closest places; lift the cap so this test only checks the radius.
    monkeypatch.setattr("app.services.requests.NOTIFY_NEARBY", 10_000)
    near_c, far_c = craftsmen(2)
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == far_c.craftsman_id)
               .values(location=to_point(FAR)))
    db.commit()
    customer = make_actor(client, db, "buyer")

    r = post_job(client, customer)
    assert r.status_code == 201, r.text
    job = r.json()
    assert (job["visibility"], job["status"], job["invitations"]) == ("open", "open", [])
    assert job["accepting_quotes"] and job["quote_count"] == 0 and job["actions"] == ["cancel"]
    opens = datetime.fromisoformat(job["open_until"]) - datetime.now(UTC)
    assert timedelta(days=6, hours=23) < opens <= timedelta(days=7)

    [entry] = [j for j in board(client, near_c) if j["id"] == job["id"]]
    assert entry["distance_km"] == 1.0 and entry["quote_count"] == 0 and not entry["matches_services"]
    assert entry["customer_name"] and entry["title"] == CUSTOM["title"]
    assert not on_board(client, far_c, job["id"])

    # The nearby craftsman was told; the far one was not.
    def told(c):
        return db.query(Notification).filter_by(user_id=c.user_id, type="request.open_job").count()
    assert told(near_c) == 1 and told(far_c) == 0

    # Any approved craftsman can open it before quoting.
    seen = view(client, near_c, job["id"])
    assert seen["my_role"] == "craftsman" and seen["invitations"] == [] and seen["actions"] == ["quote", "hide"]
    assert client.get(f"{REQUESTS}/{job['id']}/quote-draft", headers=near_c.headers).status_code == 200
    assert code(client.get(f"{REQUESTS}/{job['id']}/quote-draft", headers=far_c.headers)) == "NOT_A_PARTY"
    assert code(quote(client, far_c, job["id"])) == "NOT_A_PARTY"


def test_first_quote_joins_the_job_and_acceptance_closes_the_rest(client, db, craftsmen):  # noqa: F811
    a, b, c = craftsmen(3)
    customer = make_actor(client, db, "buyer")
    rid = post_job(client, customer).json()["id"]

    r = quote(client, a, rid)
    assert r.status_code == 201, r.text
    [inv] = r.json()["invitations"]
    assert inv["status"] == "quoted" and inv["quote"]["version"] == 1 and inv["actions"] == ["quote"]
    assert not on_board(client, a, rid)  # quoted: now under requests (role=crafting)
    crafting = client.get(REQUESTS, headers=a.headers, params={"role": "crafting"}).json()["items"]
    assert rid in [x["id"] for x in crafting]
    assert quote(client, a, rid, labour_fee=2000).status_code == 201  # a re-quote is a new version

    q_b = quote(client, b, rid).json()["invitations"][0]["quote"]
    mine = view(client, customer, rid)
    assert mine["quote_count"] == 2 and len(mine["invitations"]) == 2
    assert [j["quote_count"] for j in board(client, c) if j["id"] == rid] == [2]
    assert db.query(Notification).filter_by(user_id=customer.user_id, type="quote.received").count() == 2

    r = client.post(f"{QUOTES}/{q_b['id']}/accept", headers=customer.headers)
    assert r.status_code == 200, r.text
    after = view(client, customer, rid)
    assert after["status"] == "accepted" and not after["accepting_quotes"]
    assert sorted(i["status"] for i in after["invitations"]) == ["accepted", "closed"]
    assert not on_board(client, c, rid)
    assert code(quote(client, c, rid)) == "ILLEGAL_TRANSITION"


def test_quote_limit_hide_and_own_job(client, db, craftsmen):  # noqa: F811
    set_setting(db, "open_job_max_quotes", 1)
    try:
        a, b = craftsmen(2)
        customer = make_actor(client, db, "seller_craftsman")
        rid = post_job(client, customer).json()["id"]
        assert not on_board(client, customer, rid)  # not your own job
        assert code(quote(client, customer, rid)) == "SELF_DEALING"

        assert client.post(f"{REQUESTS}/{rid}/hide", headers=b.headers).status_code == 204
        assert client.post(f"{REQUESTS}/{rid}/hide", headers=b.headers).status_code == 204  # twice is fine
        assert not on_board(client, b, rid) and view(client, customer, rid)["quote_count"] == 0

        assert quote(client, a, rid).status_code == 201
        assert code(quote(client, b, rid)) == "ILLEGAL_TRANSITION"  # full
        assert view(client, customer, rid)["accepting_quotes"] is False
        assert view(client, a, rid)["status"] == "open"  # the quote that got in is live
    finally:
        set_setting(db, "open_job_max_quotes", 10)


def test_public_job_nobody_quoted_expires_off_the_board(client, db, craftsmen):  # noqa: F811
    [c] = craftsmen()
    customer = make_actor(client, db, "buyer")
    rid = post_job(client, customer).json()["id"]
    past = datetime.now(UTC) - timedelta(minutes=1)
    db.execute(update(ServiceRequest).where(ServiceRequest.id == rid).values(open_until=past))
    db.commit()

    assert view(client, customer, rid)["status"] == "expired"  # shown lazily
    assert not on_board(client, c, rid)
    assert rid in expire_requests(db)  # and stored by the sweep
    db.expire_all()
    assert db.get(ServiceRequest, rid).status == "expired"


def test_public_job_input_checks(client, db, craftsmen):  # noqa: F811
    [c] = craftsmen()
    customer = make_actor(client, db, "buyer")
    r = post_job(client, customer, craftsman_ids=[c.craftsman_id])
    assert r.status_code == 422  # a public job invites nobody
    r = client.post(REQUESTS, headers=customer.headers, json={**CUSTOM})
    assert r.status_code == 422  # direct needs craftsmen
    r = post_job(client, customer, delivery_location=None)
    assert code(r) == "LOCATION_REQUIRED"  # no pin given and none saved
    pending = make_actor(client, db, "pending_craftsman")
    assert code(client.get(f"{REQUESTS}/open-jobs", headers=pending.headers)) == "NOT_A_PARTY"
    buyer = make_actor(client, db, "buyer")
    assert code(client.get(f"{REQUESTS}/open-jobs", headers=buyer.headers)) == "NOT_A_PARTY"
