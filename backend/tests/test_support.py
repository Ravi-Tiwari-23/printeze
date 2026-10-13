from fastapi import Request
from sqlalchemy import select
from test_admin_security import admin_client  # noqa: F401

from app.admin.security import ROLE_PERMISSIONS, new_secret
from app.auth.dependencies import issue_session
from app.auth.security import hash_password
from app.models import StaffProfile, StaffSession, User
from app.notifications.crypto import encrypt_payload


def identity(client, sessions, email, role="CUSTOMER"):
    with sessions.begin() as db:
        user = db.scalar(select(User).where(User.email == email))
        if not user:
            user = User(email=email, role=role, email_verified=True, password_digest=hash_password("Support-test-password!"))
            db.add(user); db.flush()
            if role != "CUSTOMER":
                db.add(StaffProfile(user_id=user.id, permissions=sorted(ROLE_PERMISSIONS[role]), mfa_confirmed=True, mfa_ciphertext=encrypt_payload({"secret":new_secret()})))
        grant = issue_session(db, user, Request({"type":"http", "headers":[], "client":("test",1)}))
        if role != "CUSTOMER":
            db.add(StaffSession(session_id=grant.session.id))
        token, csrf, uid = grant.token, grant.csrf_token, user.id
    client.cookies.set("printeze_session",token,domain="testserver.local",path="/")
    return {"X-CSRF-Token":csrf}, uid


def test_support_queue_privacy_assignment_and_history(admin_client):  # noqa: F811
    client,sessions=admin_client
    headers,_=identity(client,sessions,"customer@example.com")
    assert client.post("/api/v1/support/conversations",json={"subject":"Order help","body":"Please help me"}).status_code==403
    opened=client.post("/api/v1/support/conversations",headers=headers,json={"subject":"Order help","body":"Please help me"})
    assert opened.status_code==201
    cid=opened.json()["id"]
    assert opened.json()["ticket"] is True and opened.json()["online"] is False
    identity(client,sessions,"stranger@example.com")
    assert client.get(f"/api/v1/support/conversations/{cid}").status_code==404
    agent,aid=identity(client,sessions,"agent@example.com","SUPPORT_AGENT")
    assert client.post(f"/api/v1/support/conversations/{cid}/claim",headers=agent).status_code==200
    assert client.post(f"/api/v1/support/conversations/{cid}/messages",headers=agent,json={"body":"Internal detail","internal":True,"nonce":"internal-1"}).status_code==201
    reply={"body":"We can help","nonce":"reply-1"}
    assert client.post(f"/api/v1/support/conversations/{cid}/messages",headers=agent,json=reply).status_code==201
    assert client.post(f"/api/v1/support/conversations/{cid}/messages",headers=agent,json=reply).status_code==201
    other,_=identity(client,sessions,"agent2@example.com","SUPPORT_AGENT")
    assert client.post(f"/api/v1/support/conversations/{cid}/claim",headers=other).status_code==409
    assert client.get(f"/api/v1/support/conversations/{cid}").status_code==404
    assert client.get("/api/v1/support/team").status_code==403
    agent,_=identity(client,sessions,"agent@example.com","SUPPORT_AGENT")
    assert client.patch(f"/api/v1/support/conversations/{cid}",headers=agent,json={"status":"RESOLVED"}).status_code==200
    identity(client,sessions,"customer@example.com")
    history=client.get(f"/api/v1/support/conversations/{cid}").json()
    assert history["status"]=="RESOLVED"
    assert [m["body"] for m in history["messages"]]==["Please help me","We can help"]
    manager,_=identity(client,sessions,"manager@example.com","SUPPORT_MANAGER")
    assert client.patch(f"/api/v1/support/conversations/{cid}",headers=manager,json={"status":"ACTIVE","assigned_to":aid}).status_code==200
    assert client.get("/api/v1/support/reports").status_code==200


def test_support_attachments_and_role_boundaries(admin_client,tmp_path,monkeypatch):  # noqa: F811
    from app.core.config import settings
    monkeypatch.setattr(settings,"local_upload_dir",tmp_path)
    client,sessions=admin_client
    headers,_=identity(client,sessions,"files@example.com")
    cid=client.post("/api/v1/support/conversations",headers=headers,json={"subject":"Artwork help","body":"My file"}).json()["id"]
    endpoint=f"/api/v1/support/conversations/{cid}/attachments"
    assert client.post(endpoint,headers=headers,files={"file":("bad.png",b"fake","image/png")}).status_code==415
    response=client.post(endpoint,headers=headers,files={"file":("brief.pdf",b"%PDF-1.4\n%%EOF","application/pdf")})
    assert response.status_code==201
    url=response.json()["url"]
    assert client.get(url).status_code==200
    identity(client,sessions,"other-files@example.com")
    assert client.get(url).status_code==404
    identity(client,sessions,"catalogue@example.com","CATALOGUE_MANAGER")
    assert client.get("/api/v1/support/conversations").status_code==403


def test_session_csrf_recovery_and_cross_origin_protection(admin_client):  # noqa: F811
    client,sessions=admin_client
    identity(client,sessions,"reconnect@example.com")
    assert client.get("/api/v1/auth/session/csrf").status_code==403
    response=client.get("/api/v1/auth/session/csrf",headers={"X-CSRF-Bootstrap":"1"})
    assert response.status_code==200
    csrf={"X-CSRF-Token":response.json()["csrf_token"]}
    body={"subject":"Reconnect","body":"Hello"}
    assert client.post("/api/v1/support/conversations",headers={**csrf,"Origin":"https://evil.example"},json=body).status_code==403
    assert client.post("/api/v1/support/conversations",headers=csrf,json=body).status_code==201


def test_presence_saved_replies_and_manager_controls(admin_client):  # noqa: F811
    from datetime import UTC, datetime, timedelta

    from app.models import SupportAgent
    client,sessions=admin_client
    headers,agent_id=identity(client,sessions,"presence@example.com","SUPPORT_AGENT")
    assert client.post("/api/v1/support/presence",headers=headers,json={"available":True}).status_code==200
    assert client.get("/api/v1/support/availability").json()["online"] is True
    reply=client.post("/api/v1/support/replies",headers=headers,json={"title":"Welcome","body":"How can I help?"}).json()
    assert len(client.get("/api/v1/support/replies").json())==1
    other,_=identity(client,sessions,"otheragent@example.com","SUPPORT_AGENT")
    assert client.get("/api/v1/support/replies").json()==[]
    assert client.delete(f"/api/v1/support/replies/{reply['id']}",headers=other).status_code==404
    assert client.put(f"/api/v1/support/team/{agent_id}/hours",headers=other,json={"working_hours":"Mon-Fri 09:00-17:00 IST"}).status_code==403
    manager,_=identity(client,sessions,"hoursmanager@example.com","SUPPORT_MANAGER")
    assert client.put(f"/api/v1/support/team/{agent_id}/hours",headers=manager,json={"working_hours":"Mon-Fri 09:00-17:00 IST"}).status_code==200
    with sessions.begin() as db:
        db.get(SupportAgent,agent_id).last_seen_at=datetime.now(UTC)-timedelta(minutes=2)
    assert client.get("/api/v1/support/availability").json()["online"] is False
