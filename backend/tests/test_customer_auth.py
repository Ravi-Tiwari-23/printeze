from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.rate_limit import login_limiter
from app.auth.security import verify_password
from app.core.database import Base, get_db
from app.main import app
from app.models import User


@pytest.fixture
def auth_client() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    login_limiter.clear()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions
    app.dependency_overrides.clear()
    login_limiter.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def registration_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "full_name": "Ravi Customer",
        "email": " Ravi.Customer@Example.COM ",
        "password": "Longer-password-2026!",
        "confirm_password": "Longer-password-2026!",
        "accept_terms": True,
    }
    payload.update(overrides)
    return payload


def test_customer_registration_normalizes_email_and_hashes_password(auth_client) -> None:
    client, sessions = auth_client
    response = client.post("/api/v1/auth/customer/register", json=registration_payload())

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "ravi.customer@example.com"
    assert response.json()["user"]["mobile"] is None
    assert response.json()["csrf_token"]
    assert "printeze_session=" in response.headers["set-cookie"]
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=lax" in response.headers["set-cookie"]
    with sessions() as session:
        user = session.scalar(select(User))
        assert user is not None
        assert user.password_digest.startswith("$argon2")
        assert verify_password("Longer-password-2026!", user.password_digest)

    duplicate = client.post(
        "/api/v1/auth/customer/register",
        json=registration_payload(email="RAVI.CUSTOMER@example.com"),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EMAIL_IN_USE"


def test_registration_requires_terms_and_matching_password(auth_client) -> None:
    client, _sessions = auth_client

    terms = client.post(
        "/api/v1/auth/customer/register",
        json=registration_payload(email="terms@example.com", accept_terms=False),
    )
    mismatch = client.post(
        "/api/v1/auth/customer/register",
        json=registration_payload(email="mismatch@example.com", confirm_password="different"),
    )

    assert terms.status_code == 422
    assert mismatch.status_code == 422


def test_login_session_csrf_logout_and_password_change(auth_client) -> None:
    client, _sessions = auth_client
    registered = client.post(
        "/api/v1/auth/customer/register",
        json=registration_payload(email="member@example.com"),
    ).json()
    csrf = registered["csrf_token"]

    assert client.get("/api/v1/auth/customer/me").status_code == 200
    assert client.post("/api/v1/auth/customer/logout").status_code == 403
    changed = client.post(
        "/api/v1/auth/customer/password",
        headers={"X-CSRF-Token": csrf},
        json={
            "current_password": "Longer-password-2026!",
            "new_password": "Replacement-password-2026!",
            "confirm_password": "Replacement-password-2026!",
        },
    )
    assert changed.status_code == 204
    assert client.get("/api/v1/auth/customer/me").status_code == 401

    old_login = client.post(
        "/api/v1/auth/customer/login",
        json={"email": "member@example.com", "password": "Longer-password-2026!"},
    )
    new_login = client.post(
        "/api/v1/auth/customer/login",
        json={"email": "member@example.com", "password": "Replacement-password-2026!"},
    )
    assert old_login.status_code == 401
    assert new_login.status_code == 200

    csrf = new_login.json()["csrf_token"]
    logout = client.post("/api/v1/auth/customer/logout", headers={"X-CSRF-Token": csrf})
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/customer/me").status_code == 401


def test_repeated_failed_login_is_rate_limited(auth_client) -> None:
    client, _sessions = auth_client
    payload = {"email": "missing@example.com", "password": "wrong-password"}

    responses = [client.post("/api/v1/auth/customer/login", json=payload) for _ in range(6)]

    assert [response.status_code for response in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
    assert responses[5].json()["error"]["code"] == "RATE_LIMITED"
