from app.core.errors import ERROR_CODES


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}


def test_error_codes_endpoint_lists_registry(client):
    r = client.get("/api/v1/meta/error-codes")
    assert r.status_code == 200
    assert {e["code"] for e in r.json()} == set(ERROR_CODES)


def test_unknown_path_uses_error_shape(client):
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_openapi_available(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    assert "/api/v1/health" in r.json()["paths"]
