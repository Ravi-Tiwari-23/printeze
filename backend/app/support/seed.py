"""Opt-in local support demo. Does not send email or provision staff credentials."""
from sqlalchemy import select

from app.auth.security import hash_password
from app.core.config import settings
from app.core.database import SessionLocal
from app.models import CustomerProfile, SupportConversation, SupportMessage, User


def seed_support(db):
    if settings.app_env != "development":
        raise RuntimeError("Support demos are development-only.")
    email="support-demo@example.com"
    user=db.scalar(select(User).where(User.email==email))
    if not user:
        user=db.scalar(select(User).where(User.email=="support-demo@example.test",User.role=="CUSTOMER"))
        if user:
            user.email=email
    if not user:
        user=User(email=email,password_digest=hash_password("LocalSupportDemo2026!"),role="CUSTOMER",email_verified=True)
        user.customer_profile=CustomerProfile(full_name="Local support demo")
        db.add(user);db.flush()
    for subject,status,body in [("DEMO: Print file question","QUEUED","This is a local demo conversation about a print file."),("DEMO: Delivery enquiry","WAITING","This is a local ticket example; no real order is involved.")]:
        if db.scalar(select(SupportConversation.id).where(SupportConversation.customer_id==user.id,SupportConversation.subject==subject)):
            continue
        row=SupportConversation(customer_id=user.id,subject=subject,status=status,ticket=True)
        db.add(row);db.flush()
        db.add(SupportMessage(conversation_id=row.id,sender_id=user.id,nonce="demo-opening",body=body))


def main():
    with SessionLocal.begin() as db:
        seed_support(db)
    print("Development support demo ready. Customer: support-demo@example.com / LocalSupportDemo2026! (local only). Staff still require an invitation and MFA.")


if __name__=="__main__":
    main()
