from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.notifications import EmailDelivery
from app.notifications.crypto import encrypt_payload


def enqueue_email(
    db: Session,
    template: str,
    recipient: str,
    payload: dict,
    dedupe_key: str,
) -> EmailDelivery:
    existing = db.scalar(select(EmailDelivery).where(EmailDelivery.dedupe_key == dedupe_key))
    if existing is not None:
        return existing
    delivery = EmailDelivery(
        template=template,
        recipient=recipient.strip().lower(),
        payload_ciphertext=encrypt_payload(payload),
        dedupe_key=dedupe_key,
        status="DISABLED" if settings.limited_launch else "PENDING",
    )
    db.add(delivery)
    db.flush()
    return delivery
