from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.security import token_digest
from app.core.database import Base, get_db
from app.main import app
from app.models import AuthSession, Category, CustomerProfile, Product, User


@pytest.fixture
def design_client() -> Generator[tuple[TestClient, sessionmaker, dict], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    identities = {}
    with sessions.begin() as db:
        category = Category(name="Shirts", slug="shirts")
        db.add(category)
        db.flush()
        product = Product(category_id=category.id, slug="saved-shirt", name="Saved shirt",
                          description="Shirt for saved design tests", starting_price=299,
                          preview_kind="shirt", status="active", active=True)
        db.add(product)
        db.flush()
        identities["product_id"] = product.id
        for number in (1, 2):
            user = User(email=f"customer{number}@example.com", password_digest="unused", role="CUSTOMER", email_verified=True)
            user.customer_profile = CustomerProfile(full_name=f"Customer {number}")
            db.add(user)
            db.flush()
            token, csrf = f"customer-session-{number}", f"customer-csrf-{number}"
            db.add(AuthSession(user_id=user.id, token_digest=token_digest(token), csrf_digest=token_digest(csrf),
                               session_version=1, expires_at=datetime.now(UTC) + timedelta(days=1)))
            identities[number] = {"id": user.id, "token": token, "csrf": csrf}
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions, identities
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def authenticate(client: TestClient, identity: dict) -> dict:
    client.cookies.set("printeze_session", identity["token"])
    return {"X-CSRF-Token": identity["csrf"]}


def document(product_id: str) -> dict:
    return {"version": 1, "product_id": product_id, "colour": "Navy", "canvases": [{"view": "Front", "layers": [
        {"id": "text-1", "kind": "text", "x": .2, "y": .2, "width": .4, "height": .1,
         "rotation": 0, "text": "Launch team", "style": {"fill": "#ffffff"}}
    ]}]}


def test_saved_design_round_trip_version_conflict_and_ownership(design_client) -> None:
    client, _sessions, identities = design_client
    headers = authenticate(client, identities[1])
    created = client.post("/api/v1/designs", headers=headers, json={"name": "Launch", "document": document(identities["product_id"])})
    assert created.status_code == 201
    design_id = created.json()["id"]
    assert client.get(f"/api/v1/designs/{design_id}").json()["document"]["canvases"][0]["layers"][0]["text"] == "Launch team"
    updated = client.put(f"/api/v1/designs/{design_id}", headers=headers,
                         json={"name": "Launch v2", "document": document(identities["product_id"]), "expected_version": 1})
    assert updated.json()["version"] == 2
    conflict = client.put(f"/api/v1/designs/{design_id}", headers=headers,
                          json={"name": "Stale", "document": document(identities["product_id"]), "expected_version": 1})
    assert conflict.status_code == 409

    authenticate(client, identities[2])
    assert client.get(f"/api/v1/designs/{design_id}").status_code == 404
    assert client.get("/api/v1/designs").json() == []
