import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


@pytest.fixture
def admin_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions
    app.dependency_overrides.clear()
    engine.dispose()


def test_privileged_login_requires_mfa_and_prevents_replay(admin_client):
    from app.admin.security import provision_admin, totp
    client, sessions = admin_client
    with sessions.begin() as db:
        secret = provision_admin(db, "root@example.com", "Admin-password-2026!")
    body = {"email": "root@example.com", "password": "Admin-password-2026!", "code": "000000"}
    assert client.post("/api/v1/admin/auth/login", json=body).status_code == 401
    body["code"] = totp(secret)
    response = client.post("/api/v1/admin/auth/login", json=body)
    assert response.status_code == 200
    assert client.get("/api/v1/admin/control/overview").status_code == 200
    assert client.post("/api/v1/admin/auth/login", json=body).status_code == 401
    assert client.post("/api/v1/admin/auth/register", json=body).status_code == 404
    assert client.post("/api/v1/admin/control/invitations", json={"email":"staff@example.com", "role":"CATALOGUE_MANAGER"}).status_code == 403
    csrf = {"X-CSRF-Token": response.json()["csrf_token"]}
    assert client.post("/api/v1/admin/auth/logout", headers=csrf).status_code == 200
    assert client.get("/api/v1/admin/control/overview").status_code == 401


def test_invitation_permissions_and_revocation(admin_client):
    from sqlalchemy import select

    from app.admin.security import provision_admin, totp
    from app.models import EmailDelivery
    client, sessions = admin_client
    with sessions.begin() as db:
        secret = provision_admin(db, "root@example.com", "Admin-password-2026!")
    login = client.post("/api/v1/admin/auth/login", json={"email":"root@example.com", "password":"Admin-password-2026!", "code":totp(secret)}).json()
    csrf = {"X-CSRF-Token": login["csrf_token"]}
    response = client.post("/api/v1/admin/control/invitations", headers=csrf, json={"email":"staff@example.com", "role":"CATALOGUE_MANAGER"})
    assert response.status_code == 201
    with sessions() as db:
        token = db.scalar(select(EmailDelivery).where(EmailDelivery.template == "staff_invitation")).decrypted_payload()["token"]
    setup = client.post("/api/v1/admin/auth/invitation/setup", json={"token":token}).json()
    payload = {"token":token, "password":"Staff-password-2026!", "code":totp(setup["secret"])}
    accepted = client.post("/api/v1/admin/auth/invitation/accept", json=payload)
    assert accepted.status_code == 201
    assert client.post("/api/v1/admin/auth/invitation/accept", json=payload).status_code == 409
    assert client.get("/api/v1/admin/categories").status_code == 200
    assert client.get("/api/v1/admin/orders").status_code == 403
    assert client.get("/api/v1/admin/control/staff").status_code == 403
    assert client.get("/api/v1/admin/control/payments").status_code == 403
    assert client.get("/api/v1/admin/orders",headers={"X-Admin-Key":"local-development-admin"}).status_code == 403
    staff_id = accepted.json()["staff"]["id"]
    staff_cookie = client.cookies.get("printeze_session")
    with sessions() as db:
        from app.admin.security import totp as make_code
        from app.models import StaffProfile
        from app.notifications.crypto import decrypt_payload
        root_profile = db.get(StaffProfile, login["staff"]["id"])
        secret = decrypt_payload(root_profile.mfa_ciphertext)["secret"]
        code = make_code(secret, root_profile.last_totp_counter + 1)
    root = client.post("/api/v1/admin/auth/login", json={"email":"root@example.com", "password":"Admin-password-2026!", "code":code})
    assert root.status_code == 200
    headers = {"X-CSRF-Token":root.json()["csrf_token"]}
    assert client.patch(f"/api/v1/admin/control/staff/{staff_id}", headers=headers, json={"role":"CATALOGUE_MANAGER", "permissions":["payments"]}).status_code == 422
    assert client.post(f"/api/v1/admin/control/staff/{staff_id}/revoke", headers=headers).status_code == 200
    client.cookies.set("printeze_session", staff_cookie, domain="testserver.local", path="/")
    assert client.get("/api/v1/admin/categories").status_code == 401


def test_production_rejects_legacy_admin_key(admin_client, monkeypatch):
    from app.core.config import settings
    client, _ = admin_client
    monkeypatch.setattr(settings,"app_env","production")
    assert client.get("/api/v1/admin/categories",headers={"X-Admin-Key":settings.admin_api_key}).status_code == 401


def test_refunds_are_authorizations_not_fabricated_settlement(admin_client):
    from app.admin.security import provision_admin, totp
    from app.models import Cart, Order
    client,sessions=admin_client
    with sessions.begin() as db:
        secret=provision_admin(db,"root@example.com","Admin-password-2026!")
        cart=Cart(token_hash="refund-cart");db.add(cart);db.flush()
        order=Order(cart_id=cart.id,customer={},total=599,payment_status="PAID",status="confirmed")
        unpaid=Order(cart_id=cart.id,customer={},total=599,payment_status="NOT_STARTED")
        db.add_all([order,unpaid]);db.flush();order_id,unpaid_id=order.id,unpaid.id
    logged=client.post("/api/v1/admin/auth/login",json={"email":"root@example.com","password":"Admin-password-2026!","code":totp(secret)}).json()
    csrf={"X-CSRF-Token":logged["csrf_token"]}
    assert client.post("/api/v1/admin/control/refunds",headers=csrf,json={"order_id":unpaid_id,"reason":"Customer request"}).status_code==409
    payload={"order_id":order_id,"reason":"Customer request"}
    assert client.post("/api/v1/admin/control/refunds",headers=csrf,json={**payload,"order_id":"invalid"}).status_code==422
    response=client.post("/api/v1/admin/control/refunds",headers=csrf,json=payload)
    assert response.status_code==201
    assert client.post("/api/v1/admin/control/refunds",headers=csrf,json=payload).status_code==409
    route=f"/api/v1/admin/control/refunds/{response.json()['id']}/authorize"
    authorized=client.post(route,headers=csrf)
    assert authorized.status_code==200 and authorized.json()["settled"] is False
    assert client.post(route,headers=csrf).status_code==409
    with sessions() as db:
        assert db.get(Order,order_id).payment_status=="PAID"
