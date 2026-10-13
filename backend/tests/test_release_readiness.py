from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import Base
from app.models import EmailDelivery
from app.notifications import worker
from app.notifications.outbox import enqueue_email


def test_production_checks_report_missing_settings_without_values():
    from app.core.readiness import production_issues
    config=Settings(_env_file=None,app_env="production",secret_key="private-short-value")
    issues=production_issues(config)
    assert any("SECRET_KEY" in issue for issue in issues)
    assert any("SMTP_HOST" in issue for issue in issues)
    assert any("FRONTEND_ORIGIN" in issue for issue in issues)
    assert "private-short-value" not in str(issues)


def test_outbox_claim_prevents_two_workers_sending_same_message(monkeypatch):
    engine=create_engine("sqlite://",poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine,expire_on_commit=False)
    with sessions.begin() as db:
        enqueue_email(db,"customer_welcome","test@example.com",{"name":"Test"},"concurrent-send")
    sent=[]
    def send(delivery):
        sent.append(delivery.id)
        if len(sent)==1:
            worker.deliver_due_email_ids(sessions)
    monkeypatch.setattr(worker,"send_email",send)
    worker.deliver_due_email_ids(sessions)
    assert len(sent)==1
    with sessions() as db:
        assert db.scalar(select(EmailDelivery)).status=="SENT"


def test_all_support_and_seller_templates_escape_content():
    from app.notifications.templates import render_email
    for name in ["support_acknowledgement","support_reply","support_resolved","support_escalated","seller_approved","seller_rejected","admin_seller_application"]:
        email=render_email(name,{"name":"<script>bad</script>","reference":"abc","action_url":"https://printezy.shop/support/chat","reason":"<script>bad</script>"})
        assert "<script>" not in email.html
        assert email.text


def test_ambiguous_smtp_disconnect_is_not_automatically_retried(monkeypatch):
    import smtplib
    engine=create_engine("sqlite://",poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine,expire_on_commit=False)
    with sessions.begin() as db:
        enqueue_email(db,"customer_welcome","test@example.com",{"name":"Test"},"uncertain-send")
    def disconnect(_delivery):
        raise smtplib.SMTPServerDisconnected("sensitive server text")
    monkeypatch.setattr(worker,"send_email",disconnect)
    assert worker.deliver_due_email_ids(sessions).failed==1
    assert worker.deliver_due_email_ids(sessions).attempted==0
    with sessions() as db:
        row=db.scalar(select(EmailDelivery))
        assert row.status=="UNCERTAIN" and row.last_error=="SMTPServerDisconnected"


def test_support_seed_is_idempotent_and_production_disabled(monkeypatch):
    import pytest

    from app.core.config import settings
    from app.models import SupportConversation
    from app.support.seed import seed_support
    engine=create_engine("sqlite://",poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine)
    with sessions.begin() as db:
        seed_support(db);seed_support(db)
        assert len(list(db.scalars(select(SupportConversation))))==2
    monkeypatch.setattr(settings,"app_env","production")
    with sessions() as db,pytest.raises(RuntimeError):
        seed_support(db)
