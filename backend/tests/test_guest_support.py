from sqlalchemy import select
from test_admin_security import admin_client  # noqa: F401
from test_support import identity

from app.models.support import GuestSupportTicket


def test_guest_ticket_is_private_and_staff_can_reply(admin_client):  # noqa: F811
    client, sessions = admin_client
    payload = {"email": "guest@example.com", "mobile": "9999999999", "order_number": "PRZ-10281",
               "category": "PRODUCT", "subject": "Damaged product", "body": "The printed shirt arrived damaged."}
    created = client.post("/api/v1/support/guest/tickets", json=payload)
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["ticket_number"].startswith("PRZ-SUP-")
    assert ticket["status"] == "QUEUED"
    assert "access_token" in ticket
    path = f"/api/v1/support/guest/tickets/{ticket['id']}"
    assert client.get(path).status_code == 404
    assert client.get(path, headers={"X-Ticket-Token": "wrong"}).status_code == 404
    assert client.get(path, headers={"X-Ticket-Token": ticket["access_token"]}).status_code == 200
    with sessions() as db:
        stored = db.scalar(select(GuestSupportTicket).where(GuestSupportTicket.id == ticket["id"]))
        assert stored.access_digest != ticket["access_token"]
    assert client.get("/api/v1/support/staff/guest/tickets").status_code in {401, 403}
    staff, _ = identity(client, sessions, "guest-agent@example.com", "SUPPORT_AGENT")
    rows = client.get("/api/v1/support/staff/guest/tickets")
    assert rows.status_code == 200
    assert rows.json()[0]["email"] == "guest@example.com"
    reply = client.post(f"/api/v1/support/staff/guest/tickets/{ticket['id']}/reply", headers=staff,
                        json={"body": "Please send a photo of the damage."})
    assert reply.status_code == 200
    assert reply.json()["messages"][-1]["sender"] == "SUPPORT"
    assert client.get(path, headers={"X-Ticket-Token": ticket["access_token"]}).json()["messages"][-1]["body"] == "Please send a photo of the damage."
    answer = client.post(path + "/messages", headers={"X-Ticket-Token": ticket["access_token"]},
                         json={"body": "I can send one."})
    assert answer.status_code == 201
    assert answer.json()["messages"][-1]["sender"] == "CUSTOMER"
    assert answer.json()["status"] == "QUEUED"
    changed = client.patch(f"/api/v1/support/staff/guest/tickets/{ticket['id']}?status=RESOLVED", headers=staff)
    assert changed.status_code == 200
    assert client.post(path + "/messages", headers={"X-Ticket-Token": ticket["access_token"]},
                       json={"body": "New issue"}).status_code == 409


def test_guest_attachment_requires_ticket_token(admin_client, tmp_path, monkeypatch):  # noqa: F811
    from app.core.config import settings

    monkeypatch.setattr(settings, "local_upload_dir", tmp_path)
    client, sessions = admin_client
    payload = {"email": "file@example.com", "category": "DESIGN", "subject": "Artwork issue",
               "body": "The uploaded artwork needs review."}
    ticket = client.post("/api/v1/support/guest/tickets", json=payload).json()
    path = f"/api/v1/support/guest/tickets/{ticket['id']}/attachment"
    assert client.post(path, files={"file": ("proof.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")}).status_code == 404
    headers = {"X-Ticket-Token": ticket["access_token"]}
    assert client.post(path, headers=headers, files={"file": ("proof.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")}).status_code == 201
    assert client.get(path).status_code == 404
    assert client.get(path, headers=headers).status_code == 200
    assert client.get(f"/api/v1/support/staff/guest/tickets/{ticket['id']}/attachment").status_code in {401, 403}
    agent, agent_id = identity(client, sessions, "file-agent@example.com", "SUPPORT_AGENT")
    assert client.get(f"/api/v1/support/staff/guest/tickets/{ticket['id']}/attachment").status_code == 200
    assert client.patch(f"/api/v1/support/staff/guest/tickets/{ticket['id']}/assignment", headers=agent,
                        json={"assigned_to": agent_id}).status_code == 403
    manager, _ = identity(client, sessions, "file-manager@example.com", "SUPPORT_MANAGER")
    assigned = client.patch(f"/api/v1/support/staff/guest/tickets/{ticket['id']}/assignment", headers=manager,
                            json={"assigned_to": agent_id})
    assert assigned.status_code == 200
    assert assigned.json()["assigned_to"] == agent_id
