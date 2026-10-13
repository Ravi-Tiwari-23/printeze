from fastapi.testclient import TestClient

from app.core.config import Settings, settings
from app.core.readiness import production_issues
from app.main import app
from app.notifications.worker import deliver_due_email_ids


def test_limited_configuration_retains_security_requirements():
    config = Settings(_env_file=None, app_env="production", limited_launch=True,
                      secret_key="x" * 48, frontend_origin="https://printezy.shop",
                      storage_backend="local", database_url="sqlite:///persistent.db")
    assert production_issues(config) == []
    config.secret_key = "weak"
    config.frontend_origin = "http://printezy.shop"
    issues = production_issues(config)
    assert any("SECRET_KEY" in item for item in issues)
    assert any("HTTPS" in item for item in issues)
    config.limited_launch = False
    assert any("SMTP_HOST" in item for item in production_issues(config))


def test_limited_launch_blocks_integrations_before_any_database_write(monkeypatch):
    monkeypatch.setattr(settings, "limited_launch", True)
    client = TestClient(app)
    for path in ("auth/customer/register", "auth/seller/register", "orders",
                 "payments/development/confirm", "auth/verification/resend", "auth/password/forgot"):
        for suffix in ("", "/"):
            response = client.post(f"/api/v1/{path}{suffix}", json={})
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "LIMITED_LAUNCH"
    assert client.get("/health").status_code == 200
    monkeypatch.setattr(settings, "limited_launch", False)
    assert client.post("/api/v1/auth/customer/register", json={}).status_code != 503


def test_limited_launch_worker_does_not_touch_queue_or_send(monkeypatch):
    monkeypatch.setattr(settings, "limited_launch", True)
    def forbidden_session():
        raise AssertionError("Email queue must not be touched")
    assert deliver_due_email_ids(forbidden_session).attempted == 0
