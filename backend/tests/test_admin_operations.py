"""Admin read-only views of orders, project requests and jobs (admin phase A7): the lists
filter as documented, public jobs are found by visibility, and each detail is the same record
the parties see, built for the admin role. Non-admins are refused by test_admin_access."""

from tests.actors import make_actor
from tests.helpers import API
from tests.test_job_flow import act as job_act
from tests.test_job_flow import started
from tests.test_open_jobs import post_job
from tests.test_order_flow import admin, placed, sellers  # noqa: F401 (fixtures)
from tests.test_requests import craftsmen  # noqa: F401 (fixture)

ADMIN = f"{API}/admin"


def rows(client, admin_, path, **params) -> dict:  # noqa: F811
    r = client.get(f"{ADMIN}/{path}", headers=admin_.headers, params={"limit": 100, **params})
    assert r.status_code == 200, r.text
    return r.json()


def ids(page: dict) -> list[int]:
    return [i["id"] for i in page["items"]]


def test_orders_list_filters_and_detail(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed("pickup")
    page = rows(client, admin, "orders", buyer_id=buyer.user_id)
    assert ids(page) == [o["id"]] and page["total"] == 1
    row = page["items"][0]
    assert row["status"] == "placed" and row["provider"]["kind"] == "seller"
    assert row["provider"]["id"] == seller.seller_id and row["buyer"]["user_id"] == buyer.user_id
    assert row["title"] == listing["title"] and row["item_count"] == 1 and row["total"] == o["total"]
    assert row["dispute_id"] is None

    assert o["id"] in ids(rows(client, admin, "orders", q=listing["title"][:12], status=["placed", "confirmed"]))
    assert o["id"] not in ids(rows(client, admin, "orders", buyer_id=buyer.user_id, status="completed"))
    assert o["id"] not in ids(rows(client, admin, "orders", buyer_id=buyer.user_id, delivery_method="seller_delivery"))

    detail = client.get(f"{ADMIN}/orders/{o['id']}", headers=admin.headers)
    assert detail.status_code == 200, detail.text
    d = detail.json()
    assert d["my_role"] == "admin" and d["actions"] == [] and d["contact"]["phone_visible"] is True
    assert [i["title"] for i in d["items"]] == [listing["title"]]
    assert client.get(f"{ADMIN}/orders/999999", headers=admin.headers).status_code == 404


def test_requests_list_finds_public_jobs(client, db, admin, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    public = post_job(client, customer, title="Public bench")
    assert public.status_code == 201, public.text
    direct = client.post(f"{API}/requests", headers=customer.headers, json={
        "request_type": "custom", "title": "Direct shelf", "description": "One shelf, 60 cm wide.",
        "craftsman_ids": [c.craftsman_id]})
    assert direct.status_code == 201, direct.text

    mine = rows(client, admin, "requests", customer_id=customer.user_id)
    assert set(ids(mine)) == {public.json()["id"], direct.json()["id"]}
    open_only = rows(client, admin, "requests", customer_id=customer.user_id, visibility="open")
    assert ids(open_only) == [public.json()["id"]]
    row = open_only["items"][0]
    assert row["visibility"] == "open" and row["open_until"] and row["invitation_count"] == 0
    assert row["quote_count"] == 0 and row["job_id"] is None and row["customer"]["user_id"] == customer.user_id

    direct_row = rows(client, admin, "requests", customer_id=customer.user_id, visibility="direct")["items"][0]
    assert direct_row["invitation_count"] == 1 and direct_row["open_until"] is None
    assert ids(rows(client, admin, "requests", craftsman_id=c.craftsman_id)) == [direct.json()["id"]]
    assert ids(rows(client, admin, "requests", q="Public bench", customer_id=customer.user_id)) == [public.json()["id"]]

    d = client.get(f"{ADMIN}/requests/{public.json()['id']}", headers=admin.headers).json()
    assert d["visibility"] == "open" and d["accepting_quotes"] is True and d["title"] == "Public bench"

    overview = client.get(f"{ADMIN}/overview", headers=admin.headers).json()
    assert overview["public_jobs_open"] >= 1


def test_jobs_list_and_detail(client, db, admin, craftsmen):  # noqa: F811
    customer, c, job = started(client, db, craftsmen)
    page = rows(client, admin, "jobs", craftsman_id=c.craftsman_id)
    assert ids(page) == [job["id"]]
    row = page["items"][0]
    assert row["status"] == "in_progress" and row["customer"]["user_id"] == customer.user_id
    assert row["craftsman"]["user_id"] == c.user_id and row["agreed_total"] == job["agreed_total"]
    assert row["paid_total"] == 0 and row["dispute_id"] is None

    assert job_act(client, c, job["id"], "payments", kind="advance", amount=500).status_code in (200, 201)
    assert rows(client, admin, "jobs", craftsman_id=c.craftsman_id)["items"][0]["paid_total"] == 500
    assert ids(rows(client, admin, "jobs", craftsman_id=c.craftsman_id, status="completed")) == []
    assert job["id"] in ids(rows(client, admin, "jobs", q=row["title"][:10], customer_id=customer.user_id))

    d = client.get(f"{ADMIN}/jobs/{job['id']}", headers=admin.headers).json()
    assert d["my_role"] == "admin" and d["paid_total"] == 500 and d["actions"] == []
    assert client.get(f"{ADMIN}/jobs/999999", headers=admin.headers).status_code == 404
