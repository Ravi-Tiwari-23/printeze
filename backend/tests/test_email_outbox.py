from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models import EmailDelivery
from app.notifications import worker
from app.notifications.outbox import enqueue_email
from app.notifications.templates import render_email


def test_outbox_deduplicates_and_encrypts_payload() -> None:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions.begin() as db:
        first = enqueue_email(
            db, "customer_welcome", "buyer@example.com", {"name": "Asha"}, "welcome:user-1"
        )
        second = enqueue_email(
            db, "customer_welcome", "buyer@example.com", {"name": "Changed"}, "welcome:user-1"
        )
        assert first.id == second.id
    with sessions() as db:
        deliveries = list(db.scalars(select(EmailDelivery)))
        assert len(deliveries) == 1
        assert "Asha" not in deliveries[0].payload_ciphertext
        assert deliveries[0].decrypted_payload() == {"name": "Asha"}


def test_templates_have_branded_html_and_plain_text() -> None:
    rendered = render_email(
        "customer_verify",
        {"name": "Asha", "verification_url": "https://printeze.shop/account/verify?token=secret"},
    )

    assert rendered.subject == "Verify your Printezy.shop email"
    assert "<html" in rendered.html
    assert "Printezy.shop" in rendered.html
    assert "#102C4B" in rendered.html
    assert "#E64E45" in rendered.html
    assert "https://printeze.shop/account/verify?token=secret" in rendered.text
    assert "<" not in rendered.text


def test_worker_records_retry_without_losing_delivery(monkeypatch) -> None:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions.begin() as db:
        delivery = enqueue_email(
            db, "customer_welcome", "buyer@example.com", {"name": "Asha"}, "retry:user-1"
        )
        delivery_id = delivery.id

    def fail_send(_delivery):
        raise OSError("smtp unavailable")

    monkeypatch.setattr(worker, "send_email", fail_send)
    summary = worker.deliver_due_email_ids(sessions, limit=10)

    assert summary.attempted == 1
    assert summary.sent == 0
    assert summary.failed == 1
    with sessions() as db:
        delivery = db.get(EmailDelivery, delivery_id)
        assert delivery is not None
        assert delivery.status == "RETRY"
        assert delivery.attempts == 1
        next_attempt = delivery.next_attempt_at
        if next_attempt.tzinfo is None:
            next_attempt = next_attempt.replace(tzinfo=UTC)
        assert next_attempt > datetime.now(UTC)
        assert "smtp unavailable" in delivery.last_error
