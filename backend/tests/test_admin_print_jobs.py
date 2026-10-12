from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import select
from test_seller_print_jobs import create_job
from test_seller_products import authenticate

from app.core.config import settings
from app.models import AuditEvent, EmailDelivery, Notification

pytest_plugins = ("test_seller_products",)


def test_admin_monitor_filters_redacts_lists_and_audits_private_detail(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, asset_id, _seller_headers = create_job(client, sessions, identities, directory)
        admin = {"X-Admin-Key": "local-development-admin"}
        response = client.get(
            f"/api/v1/admin/print-jobs?seller_id={identities[1]['id']}&status=NEW&order_id=",
            headers=admin,
        )
        assert response.status_code == 200
        row = response.json()["items"][0]
        assert row["seller_id"] == identities[1]["id"]
        assert row["seller_name"] == "Shop 1"
        assert "customer" not in row and "email" not in row

        detail = client.get(f"/api/v1/admin/print-jobs/{job_id}", headers=admin)
        assert detail.status_code == 200
        assert detail.json()["customer"]["city"] == "Jaipur"
        download = client.get(
            f"/api/v1/admin/print-jobs/{job_id}/assets/{asset_id}", headers=admin
        )
        assert download.status_code == 200
        assert download.headers["content-type"] == "application/pdf"
        with sessions() as db:
            actions = set(db.scalars(select(AuditEvent.action)))
            assert {"PRINT_JOB_DETAIL_VIEWED", "PRODUCTION_ASSET_DOWNLOADED"} <= actions
    settings.local_upload_dir = previous


def test_admin_auth_and_escalation_preserve_seller_ownership(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, _asset_id, _seller_headers = create_job(client, sessions, identities, directory)
        assert client.get("/api/v1/admin/print-jobs").status_code == 401
        admin = {"X-Admin-Key": "local-development-admin"}
        escalation = client.post(
            f"/api/v1/admin/print-jobs/{job_id}/escalations",
            headers=admin,
            json={"severity": "URGENT", "note": "Customer deadline requires immediate operational review."},
        )
        assert escalation.status_code == 201
        second = client.post(
            f"/api/v1/admin/print-jobs/{job_id}/escalations",
            headers=admin,
            json={"severity": "HIGH", "note": "A separate quality escalation also requires seller review."},
        )
        assert second.status_code == 201
        with sessions() as db:
            notification = db.scalar(select(Notification).where(Notification.kind == "PRINT_JOB_ESCALATED"))
            assert notification.user_id == identities[1]["id"]
            assert notification.data["severity"] == "URGENT"
            assert len(list(db.scalars(select(EmailDelivery).where(
                EmailDelivery.template == "seller_escalation"
            )))) == 2
        authenticate(client, identities[2])
        # Admin visibility does not mutate or transfer seller ownership.
        assert client.get(f"/api/v1/seller/print-jobs/{job_id}").status_code == 404
    settings.local_upload_dir = previous
