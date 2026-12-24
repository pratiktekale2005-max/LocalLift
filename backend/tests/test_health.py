from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["service"] == "LocalLift API"
    assert payload["data"]["tagline"] == "From Local Business to Digital Brand."


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "ok"
    assert data["database"]["status"] in {"not_configured", "connected", "unreachable"}
    assert "configured" in data["ai_provider"]
