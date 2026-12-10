from app.api.v1.endpoints import dashboard
from tests.fixtures.data import ADMIN_USER_PAYLOAD, payload


def test_app_starts(client):
    """Basic health check to ensure FastAPI app runs."""
    response = client.get("/docs")
    assert response.status_code == 200


def test_admin_fixture_created(admin_user):
    """Verify admin user fixture works."""
    assert admin_user.email == "admin@test.local"
    assert admin_user.role == "admin"


def test_payload_copy():
    """Verify payload helper returns a safe copy."""
    data = payload(ADMIN_USER_PAYLOAD)
    data["name"] = "Changed Name"

    assert ADMIN_USER_PAYLOAD["name"] == "Admin Tester"
    assert data["name"] == "Changed Name"


def test_dashboard_error_reaches_frontend(client, auth_headers, monkeypatch):
    def failing_metric(query):
        raise RuntimeError("Simulated dashboard query failure")

    monkeypatch.setattr(dashboard, "attendance_rate", failing_metric)
    origin = "http://localhost:3000"
    response = client.get("/api/v1/dashboard/admin", headers={**auth_headers, "Origin": origin})

    assert response.status_code == 500
    assert response.headers["Access-Control-Allow-Origin"] == origin
    assert response.json() == {"detail": "Internal server error"}
