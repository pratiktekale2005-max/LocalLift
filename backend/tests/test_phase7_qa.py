from fastapi.testclient import TestClient

from app.main import app


def test_security_headers_and_request_id() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/health", headers={"X-Request-Id": "phase7-probe-001"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-Id") == "phase7-probe-001"
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in res.headers


def test_error_response_includes_request_id_without_stack_trace(client: TestClient) -> None:
    res = client.get("/api/v1/auth/me", headers={"X-Request-Id": "err-probe-002"})
    assert res.status_code == 401
    body = res.json()
    assert "error" in body
    assert body["error"]["request_id"] == "err-probe-002"
    assert "Traceback" not in res.text

    res_auto = client.get("/api/v1/auth/me")
    assert res_auto.status_code == 401
    auto_id = res_auto.headers.get("X-Request-Id")
    assert auto_id
    assert res_auto.json()["error"]["request_id"] == auto_id
