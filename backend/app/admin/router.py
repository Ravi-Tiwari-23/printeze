from datetime import UTC, datetime, timedelta
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, model_validator
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.admin.security import (
    ROLE_PERMISSIONS,
    audit,
    consume_totp,
    new_secret,
    require_permission,
    staff_user,
    valid_counter,
)
from app.auth.customer import set_session_cookie
from app.auth.dependencies import (
    SESSION_COOKIE,
    get_current_session,
    issue_session,
    require_csrf,
    revoke_user_sessions,
)
from app.auth.rate_limit import login_limiter
from app.auth.security import hash_password, random_token, token_digest, verify_password
from app.core.config import settings
from app.core.database import get_db
from app.models import (
    AuditEvent,
    Category,
    Order,
    PaymentEvent,
    PrintJob,
    Product,
    SellerProfile,
    StaffInvitation,
    StaffProfile,
    User,
)
from app.notifications.crypto import decrypt_payload, encrypt_payload
from app.notifications.outbox import enqueue_email

auth_router = APIRouter(prefix="/admin/auth", tags=["staff-auth"])
router = APIRouter(prefix="/admin/control", tags=["admin-control"])


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)
    code: str = Field(pattern=r"^[0-9]{6}$")


class InvitationInput(BaseModel):
    email: EmailStr
    role: str
    permissions: list[str] | None = None

    @model_validator(mode="after")
    def valid_role(self):
        if self.role not in ROLE_PERMISSIONS or self.role == "SUPER_ADMIN":
            raise ValueError("Select an invited staff role")
        allowed = ROLE_PERMISSIONS[self.role]
        if self.permissions is None:
            self.permissions = sorted(allowed)
        if not set(self.permissions) <= allowed:
            raise ValueError("Permissions must be within the selected role")
        return self


class StaffUpdate(BaseModel):
    role: str
    permissions: list[str]
    active: bool = True

    @model_validator(mode="after")
    def valid_role(self):
        if self.role not in ROLE_PERMISSIONS or self.role == "SUPER_ADMIN" or not set(self.permissions) <= ROLE_PERMISSIONS[self.role]:
            raise ValueError("Invalid staff role or permissions")
        return self


class TokenInput(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class AcceptInput(TokenInput):
    password: str = Field(min_length=12, max_length=128)
    code: str = Field(pattern=r"^[0-9]{6}$")


def current_info(user: User, profile: StaffProfile) -> dict:
    return {"id":user.id, "email":user.email, "role":user.role, "permissions":profile.permissions, "status":user.status}


def grant_login(db: Session, user: User, request: Request, response: Response) -> dict:
    from app.models import StaffSession
    grant = issue_session(db, user, request)
    grant.session.expires_at = datetime.now(UTC) + timedelta(hours=12)
    db.add(StaffSession(session_id=grant.session.id))
    audit(db, user.id, "STAFF_LOGIN", user.id)
    db.commit()
    set_session_cookie(response, grant.token)
    response.headers["Cache-Control"] = "no-store"
    return {"staff":current_info(user, db.get(StaffProfile, user.id)), "csrf_token":grant.csrf_token}


@auth_router.post("/login")
def login(payload: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    key = f"admin:{request.client.host if request.client else ''}:{str(payload.email).lower()}"
    if login_limiter.blocked(key):
        raise HTTPException(429, "Try again later.")
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    profile = db.get(StaffProfile, user.id) if user else None
    if not user or user.status != "ACTIVE" or user.role not in ROLE_PERMISSIONS or not profile or not verify_password(payload.password, user.password_digest) or not consume_totp(db, profile, payload.code):
        login_limiter.record_failure(key)
        raise HTTPException(401, "Email, password or authenticator code is invalid.")
    login_limiter.clear_key(key)
    return grant_login(db, user, request, response)


@auth_router.get("/me")
def me(request: Request, response: Response, db: Session = Depends(get_db)):
    user, profile = staff_user(request, db)
    response.headers["Cache-Control"] = "no-store"
    return current_info(user, profile)


@auth_router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    session = get_current_session(request, db)
    session.revoked_at = datetime.now(UTC)
    audit(db, session.user_id, "STAFF_LOGOUT", session.user_id)
    db.commit()
    response.delete_cookie(SESSION_COOKIE)
    return {"logged_out":True}


def available_invitation(db: Session, token: str) -> StaffInvitation:
    row = db.scalar(select(StaffInvitation).where(StaffInvitation.token_digest == token_digest(token)))
    if not row or row.used_at or row.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC):
        raise HTTPException(409, "Invitation is invalid, expired or already accepted.")
    return row


@auth_router.post("/invitation/setup")
def invitation_setup(payload: TokenInput, response: Response, db: Session = Depends(get_db)):
    invitation = available_invitation(db, payload.token)
    secret = decrypt_payload(invitation.mfa_ciphertext)["secret"]
    response.headers["Cache-Control"] = "no-store"
    return {"email":invitation.email, "secret":secret, "uri":f"otpauth://totp/{quote('Printezy.shop:' + invitation.email)}?secret={secret}&issuer=Printezy.shop"}


@auth_router.post("/invitation/accept", status_code=201)
def accept_invitation(payload: AcceptInput, request: Request, response: Response, db: Session = Depends(get_db)):
    invitation = available_invitation(db, payload.token)
    counter = valid_counter(decrypt_payload(invitation.mfa_ciphertext)["secret"], payload.code)
    if counter is None:
        raise HTTPException(401, "Authenticator code is invalid.")
    if db.scalar(select(User.id).where(User.email == invitation.email)):
        raise HTTPException(409, "This email is already registered.")
    result = db.execute(update(StaffInvitation).where(StaffInvitation.id == invitation.id, StaffInvitation.used_at.is_(None)).values(used_at=datetime.now(UTC)))
    if result.rowcount != 1:
        raise HTTPException(409, "Invitation already accepted.")
    user = User(email=invitation.email, role=invitation.role, password_digest=hash_password(payload.password), email_verified=True)
    db.add(user); db.flush()
    db.add(StaffProfile(user_id=user.id, permissions=invitation.permissions, mfa_ciphertext=invitation.mfa_ciphertext, mfa_confirmed=True, last_totp_counter=counter))
    db.flush()
    audit(db, user.id, "STAFF_INVITATION_ACCEPTED", invitation.id)
    return grant_login(db, user, request, response)


@router.get("/roles")
def roles(user=Depends(require_permission("staff"))):
    return {role:sorted(permissions) for role, permissions in ROLE_PERMISSIONS.items() if role != "SUPER_ADMIN"}


@router.post("/invitations", status_code=201)
def invite(payload: InvitationInput, user=Depends(require_permission("staff")), db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Email is already registered.")
    # Replace outstanding links for this address when issuing a new invitation.
    db.execute(update(StaffInvitation).where(StaffInvitation.email == email, StaffInvitation.used_at.is_(None)).values(used_at=datetime.now(UTC)))
    token = random_token()
    row = StaffInvitation(email=email, role=payload.role, permissions=payload.permissions, token_digest=token_digest(token), mfa_ciphertext=encrypt_payload({"secret":new_secret()}), invited_by=user.id, expires_at=datetime.now(UTC)+timedelta(days=2))
    db.add(row); db.flush()
    enqueue_email(db, "staff_invitation", email, {"token":token, "role":row.role, "action_url":f"{settings.frontend_origin}/admin/invitation?token={token}"}, f"staff-invite:{row.id}")
    audit(db, user.id, "STAFF_INVITED", row.id, {"role":row.role})
    db.commit()
    return {"id":row.id, "email":row.email, "role":row.role, "expires_at":row.expires_at, "delivery":"queued"}


@router.get("/staff")
def staff(user=Depends(require_permission("staff")), db: Session = Depends(get_db)):
    return [current_info(u,p) for u,p in db.execute(select(User,StaffProfile).join(StaffProfile,StaffProfile.user_id==User.id)).all()]


@router.patch("/staff/{staff_id}")
def change_staff(staff_id: str, payload: StaffUpdate, user=Depends(require_permission("staff")), db: Session = Depends(get_db)):
    target = db.get(User,staff_id); profile = db.get(StaffProfile,staff_id)
    if not target or not profile:
        raise HTTPException(404,"Staff account not found.")
    if target.role == "SUPER_ADMIN" or target.id == user.id:
        raise HTTPException(409,"The provisioned Super Admin cannot be changed here.")
    target.role=payload.role; target.status="ACTIVE" if payload.active else "SUSPENDED"
    profile.permissions=sorted(set(payload.permissions)); target.session_version+=1
    revoke_user_sessions(db,target)
    audit(db,user.id,"STAFF_PERMISSIONS_CHANGED",staff_id,{"role":payload.role,"permissions":profile.permissions,"active":payload.active})
    db.commit()
    return current_info(target,profile)


@router.post("/staff/{staff_id}/revoke")
def revoke(staff_id: str, user=Depends(require_permission("staff")), db: Session = Depends(get_db)):
    target=db.get(User,staff_id)
    if not target or not db.get(StaffProfile,staff_id):
        raise HTTPException(404,"Staff account not found.")
    revoke_user_sessions(db,target); target.session_version+=1
    audit(db,user.id,"STAFF_SESSIONS_REVOKED",staff_id); db.commit()
    return {"revoked":True}


@router.get("/overview")
def overview(user=Depends(require_permission("overview")), db: Session = Depends(get_db)):
    counts={"sellers":(SellerProfile,"sellers"),"customers":(User,"customers"),"products":(Product,"catalogue"),"categories":(Category,"catalogue"),"orders":(Order,"orders"),"print_jobs":(PrintJob,"print_jobs"),"payment_events":(PaymentEvent,"payments")}
    permissions=db.get(StaffProfile,user.id).permissions
    return {name:db.scalar(select(func.count()).select_from(model).where(User.role=="CUSTOMER")) if model is User else db.scalar(select(func.count()).select_from(model)) for name,(model,permission) in counts.items() if permission in permissions}


@router.get("/payments")
def payments(user=Depends(require_permission("payments")), db: Session = Depends(get_db)):
    audit(db,user.id,"PAYMENTS_VIEWED","payments"); db.commit()
    return [{"id":r.id,"provider_event_id":r.provider_event_id,"payment_intent_id":r.payment_intent_id,"event_type":r.event_type,"processed_at":r.processed_at} for r in db.scalars(select(PaymentEvent).order_by(PaymentEvent.processed_at.desc()).limit(100))]


@router.get("/customers")
def customers(user=Depends(require_permission("customers")), db: Session = Depends(get_db)):
    audit(db,user.id,"CUSTOMERS_VIEWED","customers"); db.commit()
    return [{"id":u.id,"email":u.email,"status":u.status,"email_verified":u.email_verified,"created_at":u.created_at} for u in db.scalars(select(User).where(User.role=="CUSTOMER").order_by(User.created_at.desc()).limit(100))]


@router.get("/moderation")
def moderation(user=Depends(require_permission("catalogue")), db: Session = Depends(get_db)):
    return [{"id":p.id,"name":p.name,"status":p.status,"seller_id":p.seller_id} for p in db.scalars(select(Product).where(Product.seller_id.is_not(None),Product.status=="PENDING_REVIEW").limit(100))]


@router.get("/templates")
def templates(user=Depends(require_permission("catalogue")), db: Session = Depends(get_db)):
    from app.models import PrintAreaTemplate
    return [{"id":t.id,"category_id":t.category_id,"name":t.name,"areas":t.areas,"active":t.active} for t in db.scalars(select(PrintAreaTemplate).limit(100))]


@router.get("/audit")
def audit_log(user=Depends(require_permission("audit")), db: Session = Depends(get_db)):
    return [{"id":r.id,"actor_id":r.actor_id,"action":r.action,"subject_id":r.subject_id,"details":r.details,"created_at":r.created_at} for r in db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(200))]


@router.get("/reports")
def reports(user=Depends(require_permission("reports")), db: Session = Depends(get_db)):
    return {"orders_by_status":dict(db.execute(select(Order.status,func.count(Order.id)).group_by(Order.status)).all()), "payments_by_event":dict(db.execute(select(PaymentEvent.event_type,func.count(PaymentEvent.id)).group_by(PaymentEvent.event_type)).all())}


@router.get("/settings")
def configured_services(user=Depends(require_permission("settings"))):
    return {"environment":settings.app_env,"email_configured":bool(settings.smtp_host),"payment_configured":bool(settings.razorpay_key_id and settings.razorpay_key_secret),"storage":settings.active_storage_backend,"mfa_required":True,"staff_session_hours":12}


@router.get("/support")
def support_status(user=Depends(require_permission("support"))):
    return {"available":True,"message":"Open the support workspace for live queues, tickets and staff activity.","url":"/support/dashboard"}


class RefundInput(BaseModel):
    order_id: UUID
    reason: str = Field(min_length=3,max_length=1000)


@router.get("/refunds")
def refunds(user=Depends(require_permission("refunds")),db:Session=Depends(get_db)):
    from app.models import RefundAuthorization
    return [{"id":r.id,"order_id":r.order_id,"amount":r.amount,"reason":r.reason,"status":r.status,"requested_by":r.requested_by,"authorized_by":r.authorized_by} for r in db.scalars(select(RefundAuthorization).order_by(RefundAuthorization.created_at.desc()).limit(100))]


@router.post("/refunds",status_code=201)
def request_refund(payload:RefundInput,user=Depends(require_permission("refunds")),db:Session=Depends(get_db)):
    from sqlalchemy.exc import IntegrityError

    from app.models import RefundAuthorization
    order=db.get(Order,str(payload.order_id))
    if not order or order.payment_status != "PAID":
        raise HTTPException(409,"A confirmed paid order is required.")
    row=RefundAuthorization(order_id=order.id,amount=order.total,reason=payload.reason,requested_by=user.id)
    db.add(row)
    try:
        db.flush();audit(db,user.id,"REFUND_REQUESTED",row.id,{"order_id":str(order.id),"amount":str(order.total)});db.commit()
    except IntegrityError as error:
        db.rollback();raise HTTPException(409,"A refund request already exists for this order.") from error
    return {"id":row.id,"status":row.status}


@router.post("/refunds/{refund_id}/authorize")
def authorize_refund(refund_id:str,user=Depends(require_permission("refunds")),db:Session=Depends(get_db)):
    from app.models import RefundAuthorization
    if user.role != "SUPER_ADMIN":
        raise HTTPException(403,"Super Admin authorization is required.")
    result=db.execute(update(RefundAuthorization).where(RefundAuthorization.id==refund_id,RefundAuthorization.status=="REQUESTED").values(status="AUTHORIZED",authorized_by=user.id))
    if result.rowcount != 1:
        raise HTTPException(409,"Refund request is unavailable or already authorized.")
    audit(db,user.id,"REFUND_AUTHORIZED",refund_id);db.commit()
    return {"status":"AUTHORIZED","settled":False,"message":"Authorization recorded. Refund settlement must be completed through the payment provider."}
