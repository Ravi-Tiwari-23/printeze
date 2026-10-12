import argparse
import smtplib
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

from sqlalchemy import select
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
    if not settings.smtp_host:
        raise OSError("SMTP_HOST is not configured")
    rendered = render_email(delivery.template, delivery.decrypted_payload())
    message = EmailMessage()
    message["Subject"] = rendered.subject
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    message["To"] = delivery.recipient
    message.set_content(rendered.text)
    message.add_alternative(rendered.html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password or "")
        smtp.send_message(message)


def deliver_due_email_ids(
    session_factory: sessionmaker, limit: int = 50
) -> DeliverySummary:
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
        with session_factory.begin() as db:
            delivery = db.get(EmailDelivery, delivery_id)
            if delivery is None or delivery.status not in {"PENDING", "RETRY"}:
                continue
            try:
                send_email(delivery)
            except OSError as exc:
                delivery.attempts += 1
                delivery.status = "RETRY"
                delivery.last_error = str(exc)[:2000]
                delivery.next_attempt_at = now + timedelta(minutes=min(60, 2 ** delivery.attempts))
                failed += 1
            else:
                delivery.attempts += 1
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
