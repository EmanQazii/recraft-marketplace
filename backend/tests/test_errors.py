import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import ERROR_CODES, AppError, register_error_handlers


@pytest.fixture
def err_client():
    app = FastAPI()
    register_error_handlers(app)

    class Body(BaseModel):
        n: int

    @app.get("/app-error")
    def _app_error():
        raise AppError("ILLEGAL_TRANSITION", details={"from": "draft", "to": "sold_out"})

    @app.post("/validate")
    def _validate(body: Body):
        return body

    @app.get("/crash")
    def _crash():
        raise RuntimeError("boom")

    return TestClient(app, raise_server_exceptions=False)


def test_codes_are_unique_and_upper_snake():
    for code, ec in ERROR_CODES.items():
        assert code == ec.code
        assert code.isupper() and " " not in code
        assert 400 <= ec.status < 600


def test_unregistered_code_rejected():
    with pytest.raises(ValueError):
        AppError("NOT_A_REAL_CODE")


def test_app_error_shape(err_client):
    r = err_client.get("/app-error")
    assert r.status_code == 409
    assert r.json() == {
        "error": {
            "code": "ILLEGAL_TRANSITION",
            "message": ERROR_CODES["ILLEGAL_TRANSITION"].message,
            "details": {"from": "draft", "to": "sold_out"},
        }
    }


def test_validation_error_shape(err_client):
    r = err_client.post("/validate", json={"n": "x"})
    assert r.status_code == 422
    body = r.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert body["details"]["errors"][0]["loc"] == ["body", "n"]


def test_unhandled_error_hides_details(err_client):
    r = err_client.get("/crash")
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "boom" not in r.text
