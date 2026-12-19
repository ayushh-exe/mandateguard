from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_both_dependencies():
    response = client.get("/health/ready")
    assert response.status_code in (200, 503)
    assert set(response.json()["checks"].keys()) == {"postgres", "redis"}
