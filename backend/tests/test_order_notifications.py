from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import select
from test_seller_print_jobs import create_job

from app.core.config import settings
from app.fulfillment.confirmation import transition_job
from app.models import EmailDelivery, Notification, Order, PrintJob
from app.notifications.events import emit_order_confirmed
from app.notifications.templates import render_email

pytest_plugins = ("test_seller_products",)


def test_confirmed_order_notifications_are_deduplicated_and_private(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, _asset_id, seller_headers = create_job(client, sessions, identities, directory)
        with sessions.begin() as db:
            job = db.get(PrintJob, job_id)
            order = db.get(Order, job.order_id)
            order.customer = {"name": "Asha", "email": "asha@example.com", "address": "14 College Road"}
            emit_order_confirmed(db, order, [job])
            emit_order_confirmed(db, order, [job])
        with sessions() as db:
            deliveries = list(db.scalars(select(EmailDelivery)))
            assert {item.template for item in deliveries} == {
                "customer_order_confirmation", "seller_new_order", "admin_order_confirmation"
            }
            assert len(deliveries) == 3
            seller_delivery = next(item for item in deliveries if item.template == "seller_new_order")
            payload = seller_delivery.decrypted_payload()
            assert payload["action_url"].endswith(f"/seller/print-jobs/{job_id}")
            assert "artwork" not in str(payload).lower()
            assert "secret" not in str(payload).lower()

        notices = client.get("/api/v1/notifications").json()
        assert notices["unread"] == 1
        notice_id = notices["items"][0]["id"]
        assert client.post(f"/api/v1/notifications/{notice_id}/read", headers=seller_headers).status_code == 200
        assert client.get("/api/v1/notifications").json()["unread"] == 0
    settings.local_upload_dir = previous


def test_job_status_queues_customer_updates_and_templates_have_exact_subjects(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, _asset_id, _headers = create_job(client, sessions, identities, directory)
        with sessions.begin() as db:
            job = db.get(PrintJob, job_id)
            order = db.get(Order, job.order_id)
            order.customer = {"name": "Asha", "email": "asha@example.com"}
            job.status = "PACKED"
            transition_job(db, job, "SHIPPED", "SELLER", identities[1]["id"])
        with sessions() as db:
            delivery = db.scalar(select(EmailDelivery).where(EmailDelivery.template == "customer_order_shipped"))
            assert delivery.recipient == "asha@example.com"
            assert render_email(delivery.template, delivery.decrypted_payload()).subject == "Your Printezy.shop order has shipped"
            assert db.scalar(select(Notification).where(Notification.kind == "SHIPPED"))
    settings.local_upload_dir = previous
