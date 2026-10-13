import base64
import hashlib
import hmac
import secrets
import struct
import time

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_session
from app.auth.security import hash_password, token_digest
from app.core.database import get_db
from app.models import AuditEvent, StaffProfile, StaffSession, User
from app.notifications.crypto import decrypt_payload, encrypt_payload

ALL_PERMISSIONS = {"overview", "sellers", "customers", "catalogue", "orders", "payments", "refunds", "print_jobs", "support", "staff", "reports", "settings", "audit"}
ROLE_PERMISSIONS = {
    "SUPER_ADMIN": ALL_PERMISSIONS,
    "ADMIN": ALL_PERMISSIONS - {"staff", "settings"},
    "CATALOGUE_MANAGER": {"overview", "catalogue"},
    "ORDER_MANAGER": {"overview", "orders", "print_jobs"},
    "FINANCE_MANAGER": {"overview", "payments", "refunds", "reports"},
    "SUPPORT_MANAGER": {"overview", "support"},
    "SUPPORT_AGENT": {"support"},
}


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def totp(secret: str, counter: int | None = None) -> str:
    counter = int(time.time() // 30) if counter is None else counter
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return f"{(struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7fffffff) % 1000000:06d}"


def valid_counter(secret: str, code: str) -> int | None:
    current = int(time.time() // 30)
    for counter in (current - 1, current, current + 1):
        if hmac.compare_digest(totp(secret, counter), code):
            return counter
    return None


def audit(db: Session, actor: str, action: str, subject: str, details: dict | None = None) -> None:
    db.add(AuditEvent(actor_type="STAFF", actor_id=actor, action=action, subject_type="ADMIN", subject_id=subject[:100], details=details or {}))


def provision_admin(db: Session, email: str, password: str) -> str:
    if db.scalar(select(User.id).where(User.role == "SUPER_ADMIN")):
        raise ValueError("A Super Admin already exists. Use staff invitations.")
    if len(password) < 12:
        raise ValueError("Use a password of at least 12 characters.")
    secret = new_secret()
    user = User(email=email.strip().lower(), password_digest=hash_password(password), role="SUPER_ADMIN", email_verified=True)
    db.add(user)
    db.flush()
    db.add(StaffProfile(user_id=user.id, permissions=sorted(ALL_PERMISSIONS), mfa_ciphertext=encrypt_payload({"secret":secret}), mfa_confirmed=False))
    audit(db, user.id, "SUPER_ADMIN_PROVISIONED", user.id)
    return secret


def consume_totp(db: Session, profile: StaffProfile, code: str) -> bool:
    counter = valid_counter(decrypt_payload(profile.mfa_ciphertext)["secret"], code)
    if counter is None:
        return False
    result = db.execute(update(StaffProfile).where(StaffProfile.user_id == profile.user_id, StaffProfile.last_totp_counter < counter).values(last_totp_counter=counter, mfa_confirmed=True))
    return result.rowcount == 1


def staff_user(request: Request, db: Session) -> tuple[User, StaffProfile]:
    session = get_current_session(request, db)
    user = session.user
    profile = db.get(StaffProfile, user.id)
    if user.role not in ROLE_PERMISSIONS or not profile:
        raise HTTPException(401, {"code":"STAFF_AUTH_REQUIRED", "message":"Sign in with a staff account."})
    if user.status != "ACTIVE" or not profile.mfa_confirmed:
        raise HTTPException(403, {"code":"STAFF_REQUIRED", "message":"An active staff account with MFA is required."})
    if not db.get(StaffSession,session.id):
        raise HTTPException(403, {"code":"MFA_SESSION_REQUIRED", "message":"Sign in through the admin MFA login."})
    return user, profile


def require_permission(permission: str):
    def guard(request: Request, db: Session = Depends(get_db)) -> User:
        user, profile = staff_user(request, db)
        if permission not in profile.permissions:
            audit(db,user.id,"PERMISSION_DENIED",request.url.path,{"permission":permission})
            db.commit()
            raise HTTPException(403, {"code":"PERMISSION_DENIED", "message":"Your staff permissions do not allow this action."})
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            session = get_current_session(request, db)
            if not hmac.compare_digest(token_digest(request.headers.get("X-CSRF-Token", "")), session.csrf_digest):
                raise HTTPException(403, {"code":"CSRF_FAILED", "message":"Request verification failed."})
        return user
    return guard


def path_permission(path: str) -> str:
    section = path.split("/admin/", 1)[-1].split("/", 1)[0]
    return {"sellers":"sellers", "seller-products":"catalogue", "products":"catalogue", "product-images":"catalogue", "categories":"catalogue", "print-area-templates":"catalogue", "orders":"orders", "bulk-requests":"orders", "design-requests":"orders", "artwork":"print_jobs", "print-jobs":"print_jobs", "dashboard":"catalogue"}.get(section, "settings")
