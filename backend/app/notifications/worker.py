import argparse
import smtplib
import ssl
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

from cryptography.fernet import InvalidToken
from sqlalchemy import select, update
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.notifications import EmailDelivery
from app.notifications.templates import render_email


@dataclass(frozen=True)
class DeliverySummary:
    attempted: int
    sent: int
    failed: int


def send_email(delivery: EmailDelivery) -> None:
    if settings.limited_launch:
        raise OSError("Email is disabled during limited launch")
    if not settings.smtp_host:
        raise OSError("SMTP_HOST is not configured")
    rendered = render_email(delivery.template, delivery.decrypted_payload())
    message = EmailMessage()
    message["Subject"] = rendered.subject
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    message["To"] = delivery.recipient
    message["Reply-To"] = settings.support_email
    message["Message-ID"] = f"<{delivery.id}@printezy.shop>"
    message.set_content(rendered.text)
    message.add_alternative(rendered.html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password or "")
        smtp.send_message(message)


def deliver_due_email_ids(
    session_factory: sessionmaker, limit: int = 50
) -> DeliverySummary:
    if settings.limited_launch:
        return DeliverySummary(attempted=0, sent=0, failed=0)
    now = datetime.now(UTC)
    with session_factory() as db:
        ids = list(
            db.scalars(
                select(EmailDelivery.id)
                .where(
                    EmailDelivery.status.in_(["PENDING", "RETRY"]),
                    EmailDelivery.next_attempt_at <= now,
                )
                .order_by(EmailDelivery.created_at)
                .limit(limit)
            )
        )
    sent = 0
    failed = 0
    for delivery_id in ids:
        # Commit an atomic claim before contacting SMTP. A crashed SENDING delivery
        # needs operator reconciliation, not automatic resend (SMTP has no idempotency API).
        with session_factory.begin() as db:
            claimed = db.execute(update(EmailDelivery).where(
                EmailDelivery.id == delivery_id,
                EmailDelivery.status.in_(["PENDING", "RETRY"]),
                EmailDelivery.next_attempt_at <= now,
            ).values(status="SENDING", attempts=EmailDelivery.attempts + 1))
            if claimed.rowcount != 1:
                continue
        with session_factory.begin() as db:
            delivery = db.get(EmailDelivery, delivery_id)
            if delivery is None or delivery.status != "SENDING":
                continue
            try:
                send_email(delivery)
            except (smtplib.SMTPServerDisconnected, TimeoutError) as exc:
                delivery.status = "UNCERTAIN"
                delivery.last_error = type(exc).__name__
                failed += 1
            except InvalidToken:
                delivery.status = "FAILED"
                delivery.last_error = "InvalidEncryptedPayload"
                failed += 1
            except (OSError, ValueError) as exc:
                delivery.status = "RETRY" if delivery.attempts < 8 else "FAILED"
                delivery.last_error = type(exc).__name__
                delivery.next_attempt_at = now + timedelta(minutes=min(60, 2 ** delivery.attempts))
                failed += 1
            else:
                delivery.status = "SENT"
                delivery.sent_at = now
                delivery.last_error = ""
                delivery.payload_ciphertext = encrypt_sent_payload_marker(delivery)
                sent += 1
    return DeliverySummary(attempted=len(ids), sent=sent, failed=failed)


def encrypt_sent_payload_marker(delivery: EmailDelivery) -> str:
    from app.notifications.crypto import encrypt_payload

    return encrypt_payload({"delivered_template": delivery.template})


def main() -> None:
    from app.core.database import SessionLocal

    parser = argparse.ArgumentParser(description="Deliver queued Printezy.shop transactional emails.")
    parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
    parser.add_argument("--interval", type=int, default=15, help="Seconds between batches.")
    args = parser.parse_args()
    while True:
        summary = deliver_due_email_ids(SessionLocal)
        print(f"attempted={summary.attempted} sent={summary.sent} failed={summary.failed}")
        if args.once:
            return
        time.sleep(max(2, args.interval))


if __name__ == "__main__":
    main()
