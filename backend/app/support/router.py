import hmac
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.admin.security import audit, require_permission
from app.auth.dependencies import get_current_user, require_csrf
from app.auth.rate_limit import FixedWindowLimiter
from app.auth.security import random_token, token_digest
from app.core.config import settings
from app.core.database import get_db
from app.core.storage import save_upload
from app.customization.uploads import private_response
from app.models import StaffProfile, User
from app.models.support import (
    GuestSupportMessage,
    GuestSupportTicket,
    SupportAgent,
    SupportAttachment,
    SupportConversation,
    SupportMessage,
    SupportReply,
)
from app.notifications.events import notify
from app.notifications.outbox import enqueue_email

router = APIRouter(prefix="/support", tags=["support"])
guest_limiter = FixedWindowLimiter(5, 3600)
limiter = FixedWindowLimiter(30, 60)
MANAGERS = {"SUPER_ADMIN", "ADMIN", "SUPPORT_MANAGER"}
TERMINAL = {"RESOLVED", "CLOSED"}


class GuestTicketInput(BaseModel):
    email: EmailStr
    mobile: str | None = Field(default=None, max_length=40)
    order_number: str | None = Field(default=None, max_length=80)
    category: Literal["ORDER", "PAYMENT", "DESIGN", "DELIVERY", "PRODUCT", "BULK", "OTHER"]
    subject: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=10, max_length=4000)


class GuestMessageInput(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


def guest_detail(db: Session, row: GuestSupportTicket) -> dict:
    messages = db.scalars(select(GuestSupportMessage).where(GuestSupportMessage.ticket_id == row.id).order_by(GuestSupportMessage.created_at, GuestSupportMessage.id))
    return {"id": row.id, "ticket_number": f"PRZ-SUP-{row.id[:8].upper()}", "subject": row.subject,
            "category": row.category, "status": row.status, "priority": row.priority,
            "order_number": row.order_number, "assigned_to": row.assigned_to,
            "has_attachment": bool(row.attachment_key), "created_at": row.created_at, "updated_at": row.updated_at,
            "messages": [{"id": m.id, "sender": m.sender, "body": m.body, "created_at": m.created_at} for m in messages]}


def guest_ticket(db: Session, ticket_id: str, token: str) -> GuestSupportTicket:
    row = db.get(GuestSupportTicket, ticket_id)
    if not row or not token or not hmac.compare_digest(row.access_digest, token_digest(token)):
        raise HTTPException(404, "Ticket not found.")
    return row


@router.post("/guest/tickets", status_code=201)
def open_guest_ticket(payload: GuestTicketInput, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if guest_limiter.blocked(ip):
        raise HTTPException(429, "Please wait before creating another request.")
    token = random_token()
    row = GuestSupportTicket(access_digest=token_digest(token), email=str(payload.email).lower(),
                             mobile=payload.mobile, order_number=payload.order_number,
                             category=payload.category, subject=payload.subject)
    db.add(row)
    db.flush()
    db.add(GuestSupportMessage(ticket_id=row.id, sender="CUSTOMER", body=payload.body))
    db.commit()
    guest_limiter.record_failure(ip)
    return {**guest_detail(db, row), "access_token": token}


@router.get("/guest/tickets/{ticket_id}")
def read_guest_ticket(ticket_id: str, x_ticket_token: str = Header(default=""), db: Session = Depends(get_db)):
    return guest_detail(db, guest_ticket(db, ticket_id, x_ticket_token))


@router.post("/guest/tickets/{ticket_id}/messages", status_code=201)
def reply_guest_ticket(ticket_id: str, payload: GuestMessageInput, x_ticket_token: str = Header(default=""), db: Session = Depends(get_db)):
    row = guest_ticket(db, ticket_id, x_ticket_token)
    if row.status in TERMINAL:
        raise HTTPException(409, "This ticket is resolved.")
    db.add(GuestSupportMessage(ticket_id=row.id, sender="CUSTOMER", body=payload.body))
    row.status = "QUEUED"
    row.updated_at = now()
    db.commit()
    return guest_detail(db, row)


@router.post("/guest/tickets/{ticket_id}/attachment", status_code=201)
async def guest_attachment(ticket_id: str, file: UploadFile = File(...), x_ticket_token: str = Header(default=""), db: Session = Depends(get_db)):
    row = guest_ticket(db, ticket_id, x_ticket_token)
    if row.status in TERMINAL or row.attachment_key:
        raise HTTPException(409, "This request cannot accept another attachment.")
    key, size = await save_upload(file, f"support/guest/{ticket_id}")
    row.attachment_key, row.attachment_type = key, file.content_type
    db.commit()
    return {"attached": True, "byte_size": size}


@router.get("/guest/tickets/{ticket_id}/attachment")
def guest_attachment_download(ticket_id: str, x_ticket_token: str = Header(default=""), db: Session = Depends(get_db)):
    row = guest_ticket(db, ticket_id, x_ticket_token)
    if not row.attachment_key:
        raise HTTPException(404, "Attachment not found.")
    response = private_response(row.attachment_key, row.attachment_type)
    response.headers["Content-Disposition"] = "attachment"
    return response


@router.get("/staff/guest/tickets/{ticket_id}/attachment")
def staff_guest_attachment(ticket_id: str, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row = db.get(GuestSupportTicket, ticket_id)
    if not row or not row.attachment_key:
        raise HTTPException(404, "Attachment not found.")
    response = private_response(row.attachment_key, row.attachment_type)
    response.headers["Content-Disposition"] = "attachment"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@router.get("/staff/guest/tickets")
def staff_guest_tickets(user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    rows = db.scalars(select(GuestSupportTicket).order_by(GuestSupportTicket.updated_at.desc()).limit(200))
    return [{**guest_detail(db, row), "email": row.email, "mobile": row.mobile} for row in rows]


@router.post("/staff/guest/tickets/{ticket_id}/reply", dependencies=[Depends(require_csrf)])
def staff_guest_reply(ticket_id: str, payload: GuestMessageInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row = db.get(GuestSupportTicket, ticket_id)
    if not row:
        raise HTTPException(404, "Ticket not found.")
    db.add(GuestSupportMessage(ticket_id=row.id, sender="SUPPORT", body=payload.body))
    row.assigned_to = user.id
    row.status = "WAITING"
    row.updated_at = now()
    db.commit()
    return guest_detail(db, row)


@router.patch("/staff/guest/tickets/{ticket_id}", dependencies=[Depends(require_csrf)])
def staff_guest_update(ticket_id: str, status: Literal["QUEUED", "WAITING", "RESOLVED"], user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row = db.get(GuestSupportTicket, ticket_id)
    if not row:
        raise HTTPException(404, "Ticket not found.")
    row.status = status
    row.assigned_to = user.id
    row.updated_at = now()
    db.commit()
    return guest_detail(db, row)


class GuestAssignmentInput(BaseModel):
    assigned_to: str | None = None


@router.patch("/staff/guest/tickets/{ticket_id}/assignment", dependencies=[Depends(require_csrf)])
def assign_guest_ticket(ticket_id: str, payload: GuestAssignmentInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    manager(user)
    row = db.get(GuestSupportTicket, ticket_id)
    if not row:
        raise HTTPException(404, "Ticket not found.")
    if payload.assigned_to:
        profile = db.get(StaffProfile, payload.assigned_to)
        assigned = db.get(User, payload.assigned_to) if profile else None
        if not profile or "support" not in profile.permissions or not assigned or assigned.status != "ACTIVE":
            raise HTTPException(422, "Choose an active support agent.")
    row.assigned_to = payload.assigned_to
    row.updated_at = now()
    db.commit()
    audit(db, user.id, "GUEST_SUPPORT_ASSIGNED", ticket_id)
    return guest_detail(db, row)


def now():
    return datetime.now(UTC)


def recent(value, seconds=60):
    return value is not None and value.replace(tzinfo=UTC) > now() - timedelta(seconds=seconds)


def actor(request: Request, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "CUSTOMER":
        require_permission("support")(request, db)
    return user


def manager(user):
    if user.role not in MANAGERS:
        raise HTTPException(403, "Support manager access required.")


def throttle(user):
    if limiter.blocked(user.id):
        raise HTTPException(429, "Please wait before sending more requests.")
    limiter.record_failure(user.id)


def conversation(db, cid, user):
    row = db.get(SupportConversation, cid)
    if not row or (user.role == "CUSTOMER" and row.customer_id != user.id) or (
        user.role not in MANAGERS | {"CUSTOMER"} and row.assigned_to != user.id
    ):
        raise HTTPException(404, "Conversation not found.")
    return row


def online_agents(db):
    agents = db.scalars(select(SupportAgent).join(User).join(StaffProfile).where(
        SupportAgent.available.is_(True), SupportAgent.last_seen_at > now() - timedelta(seconds=60), User.status == "ACTIVE"
    ))
    return [a for a in agents if "support" in db.get(StaffProfile, a.user_id).permissions]


def summary(row):
    return {"id":row.id,"subject":row.subject,"status":row.status,"assigned_to":row.assigned_to,
            "ticket":row.ticket,"category":row.category,"priority":row.priority,"created_at":row.created_at,"updated_at":row.updated_at}


def email_event(db, row, template, key):
    user = db.get(User, row.customer_id)
    enqueue_email(db, template, user.email, {"reference":row.id,"action_url":f"{settings.frontend_origin}/account/support?conversation={row.id}"}, key)


class OpenInput(BaseModel):
    subject: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=1, max_length=4000)


class MessageInput(BaseModel):
    body: str = Field(min_length=1, max_length=4000)
    nonce: str = Field(min_length=1, max_length=80)
    internal: bool = False
    attachment_id: str | None = None


class ChangeInput(BaseModel):
    status: Literal["QUEUED","ASSIGNED","ACTIVE","WAITING","ESCALATED","RESOLVED","CLOSED"] | None = None
    category: Literal["GENERAL","ORDER","PAYMENT","DESIGN","DELIVERY"] | None = None
    priority: Literal["LOW","NORMAL","HIGH","URGENT"] | None = None
    ticket: bool | None = None
    assigned_to: str | None = None


class PresenceInput(BaseModel):
    available: bool = True


class ActivityInput(BaseModel):
    typing: bool = False


@router.get("/availability")
def availability(db: Session = Depends(get_db)):
    return {"online":bool(online_agents(db)),"email":settings.support_email}


@router.post("/conversations", status_code=201, dependencies=[Depends(require_csrf)])
def open_conversation(payload: OpenInput, user=Depends(actor), db: Session = Depends(get_db)):
    if user.role != "CUSTOMER":
        raise HTTPException(403, "Open conversations from a customer account.")
    throttle(user)
    online = bool(online_agents(db))
    row = SupportConversation(customer_id=user.id, subject=payload.subject.strip(), ticket=not online)
    db.add(row); db.flush()
    db.add(SupportMessage(conversation_id=row.id,sender_id=user.id,nonce="opening",body=payload.body))
    email_event(db,row,"support_acknowledgement",f"support:opened:{row.id}")
    audit(db,user.id,"SUPPORT_OPENED",row.id)
    db.commit()
    return {**summary(row),"online":online}


@router.get("/conversations")
def list_conversations(user=Depends(actor), db: Session = Depends(get_db)):
    query = select(SupportConversation)
    if user.role == "CUSTOMER":
        query = query.where(SupportConversation.customer_id == user.id)
    elif user.role not in MANAGERS:
        query = query.where(or_(SupportConversation.assigned_to == user.id, SupportConversation.assigned_to.is_(None)))
    return [summary(row) for row in db.scalars(query.order_by(SupportConversation.updated_at.desc()).limit(200))]


@router.get("/conversations/{cid}")
def read_conversation(cid: str, user=Depends(actor), db: Session = Depends(get_db)):
    row = conversation(db,cid,user)
    query = select(SupportMessage).where(SupportMessage.conversation_id == cid)
    if user.role == "CUSTOMER":
        query = query.where(SupportMessage.internal.is_(False))
    messages = list(db.scalars(query.order_by(SupportMessage.created_at.desc(),SupportMessage.id.desc()).limit(500)))
    messages.reverse()
    other_read = row.staff_read_at if user.role == "CUSTOMER" else row.customer_read_at
    return {**summary(row),"viewer_id":user.id,"typing":recent(row.staff_typing_at if user.role=="CUSTOMER" else row.customer_typing_at,5),
            "online":bool(online_agents(db)) if user.role=="CUSTOMER" else recent(row.customer_seen_at),
            "messages":[{"id":m.id,"body":m.body,"internal":m.internal,"mine":m.sender_id==user.id,
                         "created_at":m.created_at,"read":bool(other_read and not m.internal and m.created_at.replace(tzinfo=UTC)<=other_read.replace(tzinfo=UTC)),
                         "attachment_url":f"/api/v1/support/attachments/{m.attachment_id}" if m.attachment_id else None} for m in messages]}


@router.post("/conversations/{cid}/activity", dependencies=[Depends(require_csrf)])
def activity(cid: str, payload: ActivityInput, user=Depends(actor), db: Session = Depends(get_db)):
    row = conversation(db,cid,user)
    if user.role == "CUSTOMER":
        row.customer_read_at = row.customer_seen_at = now()
        row.customer_typing_at = now() if payload.typing else None
    else:
        row.staff_read_at = now()
        row.staff_typing_at = now() if payload.typing else None
    db.commit()
    return {"ok":True}


@router.post("/conversations/{cid}/claim", dependencies=[Depends(require_csrf)])
def claim(cid: str, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    result = db.execute(update(SupportConversation).where(SupportConversation.id==cid,SupportConversation.assigned_to.is_(None),SupportConversation.status.not_in(TERMINAL)).values(assigned_to=user.id,status="ASSIGNED",updated_at=now()))
    if result.rowcount != 1:
        raise HTTPException(409, "This conversation was already claimed or closed.")
    audit(db,user.id,"SUPPORT_CLAIMED",cid); db.commit()
    return {"assigned_to":user.id}


@router.post("/conversations/{cid}/messages", status_code=201, dependencies=[Depends(require_csrf)])
def send_message(cid: str, payload: MessageInput, user=Depends(actor), db: Session = Depends(get_db)):
    row = conversation(db,cid,user)
    if row.status in TERMINAL:
        raise HTTPException(409,"A manager must reopen this ticket before new messages can be sent.")
    if payload.internal and user.role == "CUSTOMER":
        raise HTTPException(403,"Internal notes are staff-only.")
    existing = db.scalar(select(SupportMessage).where(SupportMessage.conversation_id==cid,SupportMessage.sender_id==user.id,SupportMessage.nonce==payload.nonce))
    if existing:
        return {"id":existing.id}
    throttle(user)
    if payload.attachment_id:
        asset = db.get(SupportAttachment,payload.attachment_id)
        if not asset or asset.conversation_id!=cid or asset.uploaded_by!=user.id:
            raise HTTPException(404,"Attachment not found.")
    message = SupportMessage(conversation_id=cid,sender_id=user.id,**payload.model_dump())
    db.add(message)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing=db.scalar(select(SupportMessage).where(SupportMessage.conversation_id==cid,SupportMessage.sender_id==user.id,SupportMessage.nonce==payload.nonce))
        if existing:
            return {"id":existing.id}
        raise
    row.updated_at = now()
    if row.assigned_to and row.status in {"QUEUED","ASSIGNED","WAITING"}:
        row.status="ACTIVE"
    if user.role != "CUSTOMER" and not payload.internal:
        email_event(db,row,"support_reply",f"support:reply:{message.id}")
    recipient = row.assigned_to if user.role=="CUSTOMER" else row.customer_id
    if recipient and not payload.internal:
        notify(db,user_id=recipient,audience="SUPPORT",kind="SUPPORT_REPLY",title="New support reply",body="Open your secure conversation to read the reply.",data={"url":f"/account/support?conversation={cid}" if user.role!="CUSTOMER" else f"/support/dashboard?conversation={cid}"},dedupe_key=f"support:notification:{message.id}")
    db.commit()
    return {"id":message.id}


@router.patch("/conversations/{cid}", dependencies=[Depends(require_csrf)])
def change(cid: str, payload: ChangeInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row = conversation(db,cid,user)
    if row.status in TERMINAL and payload.status and payload.status not in TERMINAL:
        manager(user)
    if "assigned_to" in payload.model_fields_set:
        manager(user)
        profile = db.get(StaffProfile,payload.assigned_to) if payload.assigned_to else None
        assigned = db.get(User,payload.assigned_to) if profile else None
        if payload.assigned_to and (not profile or "support" not in profile.permissions or assigned.status!="ACTIVE"):
            raise HTTPException(422,"Select an active support agent.")
    for key,value in payload.model_dump(exclude_unset=True).items():
        if value is not None or key=="assigned_to":
            setattr(row,key,value)
    if row.status in {"ASSIGNED","ACTIVE"} and not row.assigned_to:
        raise HTTPException(409,"Assign an agent first.")
    row.updated_at=now()
    audit(db,user.id,"SUPPORT_UPDATED",cid,payload.model_dump(exclude_unset=True))
    if payload.status=="RESOLVED":
        email_event(db,row,"support_resolved",f"support:resolved:{cid}:{row.updated_at.isoformat()}")
    if payload.status=="ESCALATED":
        row.ticket=True
        enqueue_email(db,"support_escalated",settings.admin_notification_email,{"reference":cid,"action_url":f"{settings.frontend_origin}/support/dashboard"},f"support:escalated:{cid}:{row.updated_at.isoformat()}")
    db.commit()
    return summary(row)


@router.post("/conversations/{cid}/attachments", status_code=201, dependencies=[Depends(require_csrf)])
async def attachment(cid: str, file: UploadFile = File(...), user=Depends(actor), db: Session = Depends(get_db)):
    row=conversation(db,cid,user)
    if row.status in TERMINAL:
        raise HTTPException(409,"This conversation is closed.")
    throttle(user)
    key,size=await save_upload(file,f"support/{cid}")
    asset=SupportAttachment(conversation_id=cid,uploaded_by=user.id,storage_key=key,filename=Path(file.filename or "attachment").name[:255],media_type=file.content_type,byte_size=size)
    db.add(asset);db.commit()
    return {"id":asset.id,"url":f"/api/v1/support/attachments/{asset.id}"}


@router.get("/attachments/{asset_id}")
def download(asset_id: str, user=Depends(actor), db: Session = Depends(get_db)):
    asset=db.get(SupportAttachment,asset_id)
    if not asset:
        raise HTTPException(404,"Attachment not found.")
    conversation(db,asset.conversation_id,user)
    if user.role=="CUSTOMER" and asset.uploaded_by!=user.id and not db.scalar(select(SupportMessage.id).where(SupportMessage.attachment_id==asset.id,SupportMessage.internal.is_(False))):
        raise HTTPException(404,"Attachment not found.")
    response=private_response(asset.storage_key,asset.media_type)
    response.headers["Content-Disposition"]="attachment"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response


@router.post("/presence", dependencies=[Depends(require_csrf)])
def presence(payload: PresenceInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row=db.get(SupportAgent,user.id)
    if not row:
        row=SupportAgent(user_id=user.id);db.add(row)
    row.available=payload.available;row.last_seen_at=now();db.commit()
    return {"id":user.id,"email":user.email,"role":user.role,"available":row.available,"working_hours":row.working_hours}


@router.get("/team")
def team(user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    manager(user)
    profiles=db.scalars(select(StaffProfile).join(User).where(User.status=="ACTIVE"))
    result=[]
    for profile in profiles:
        if "support" in profile.permissions:
            agent=db.get(SupportAgent,profile.user_id)
            result.append({"id":profile.user_id,"email":db.get(User,profile.user_id).email,"online":bool(agent and agent.available and recent(agent.last_seen_at)),"working_hours":agent.working_hours if agent else "Not configured"})
    return result


class HoursInput(BaseModel):
    working_hours: str = Field(min_length=3,max_length=500)


@router.put("/team/{uid}/hours", dependencies=[Depends(require_csrf)])
def hours(uid: str, payload: HoursInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    manager(user)
    profile=db.get(StaffProfile,uid)
    if not profile or "support" not in profile.permissions:
        raise HTTPException(404,"Agent not found.")
    agent=db.get(SupportAgent,uid)
    if not agent:
        agent=SupportAgent(user_id=uid);db.add(agent)
    agent.working_hours=payload.working_hours
    audit(db,user.id,"SUPPORT_HOURS_UPDATED",uid);db.commit()
    return {"ok":True}


@router.get("/reports")
def reports(user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    manager(user)
    return [{"agent_id":agent,"status":status,"count":count} for agent,status,count in db.execute(select(SupportConversation.assigned_to,SupportConversation.status,func.count()).group_by(SupportConversation.assigned_to,SupportConversation.status))]


class ReplyInput(BaseModel):
    title: str = Field(min_length=1,max_length=100)
    body: str = Field(min_length=1,max_length=4000)


@router.get("/replies")
def replies(user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    return [{"id":r.id,"title":r.title,"body":r.body} for r in db.scalars(select(SupportReply).where(SupportReply.user_id==user.id))]


@router.post("/replies", status_code=201, dependencies=[Depends(require_csrf)])
def save_reply(payload: ReplyInput, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row=SupportReply(user_id=user.id,**payload.model_dump());db.add(row);db.commit()
    return {"id":row.id}


@router.delete("/replies/{rid}", dependencies=[Depends(require_csrf)])
def delete_reply(rid: str, user=Depends(require_permission("support")), db: Session = Depends(get_db)):
    row=db.get(SupportReply,rid)
    if not row or row.user_id!=user.id:
        raise HTTPException(404,"Saved reply not found.")
    db.delete(row);db.commit()
    return {"deleted":True}
