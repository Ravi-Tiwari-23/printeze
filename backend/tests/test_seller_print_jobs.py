from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import select
from test_seller_products import authenticate, payload

from app.core.config import settings
from app.models import (
    AuditEvent,
    Cart,
    EmailDelivery,
    Notification,
    Order,
    OrderItem,
    PrintJob,
    PrintJobEvent,
    ProductionAsset,
)

pytest_plugins = ("test_seller_products",)


def create_job(client, sessions, identities, directory: str) -> tuple[str, str, dict]:
    headers = authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products",
        headers=headers,
        json=payload(identities["approved_category"]),
    ).json()
    with sessions.begin() as db:
        cart = Cart(customer_id=None, token_hash="seller-job-cart")
        db.add(cart)
        db.flush()
        order = Order(
            cart_id=cart.id,
            status="confirmed",
            customer={"city": "Jaipur", "postcode": "302001"},
            total="3588.00",
            payment_status="PAID",
        )
        db.add(order)
        db.flush()
        item = OrderItem(
            order_id=order.id,
            product_id=product["id"],
            seller_id=identities[1]["id"],
            quantity=12,
            unit_price="299.00",
            snapshot={"name": "Team shirt", "variant_name": "Navy / L"},
            pricing_snapshot={"total": "3588.00"},
        )
        db.add(item)
        db.flush()
        job = PrintJob(
            order_id=order.id,
            order_item_id=item.id,
            seller_id=identities[1]["id"],
            product_id=product["id"],
            status="NEW",
            quantity=12,
            product_snapshot=item.snapshot,
            pricing_snapshot=item.pricing_snapshot,
            design_snapshot={"views": ["front"]},
        )
        db.add(job)
        db.flush()
        key = f"production/{job.id}/specification.pdf"
        path = Path(directory) / key
        path.parent.mkdir(parents=True)
        path.write_bytes(b"%PDF-1.4 seller specification")
        asset = ProductionAsset(print_job_id=job.id, view="all", kind="SPECIFICATION", storage_key=key)
        db.add_all([asset, PrintJobEvent(print_job_id=job.id, from_status=None, to_status="NEW", actor_type="SYSTEM")])
        db.flush()
        return job.id, asset.id, headers


def test_seller_jobs_are_filterable_downloadable_and_strictly_owned(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, asset_id, _headers = create_job(client, sessions, identities, directory)
        response = client.get("/api/v1/seller/print-jobs?status=NEW&search=Team")
        assert response.status_code == 200
        assert response.json()["total"] == 1
        detail = client.get(f"/api/v1/seller/print-jobs/{job_id}")
        assert detail.json()["assets"][0]["kind"] == "SPECIFICATION"
        download = client.get(f"/api/v1/seller/print-jobs/{job_id}/assets/{asset_id}")
        assert download.status_code == 200
        assert download.headers["content-type"] == "application/pdf"

        authenticate(client, identities[2])
        assert client.get(f"/api/v1/seller/print-jobs/{job_id}").status_code == 404
        assert client.get(f"/api/v1/seller/print-jobs/{job_id}/assets/{asset_id}").status_code == 404
    settings.local_upload_dir = previous


def test_seller_can_transition_and_report_production_problems(product_client) -> None:
    client, sessions, identities = product_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        job_id, _asset_id, headers = create_job(client, sessions, identities, directory)
        moved = client.post(
            f"/api/v1/seller/print-jobs/{job_id}/transition",
            headers=headers,
            json={"to_status": "READY_FOR_PRODUCTION", "note": "Artwork reviewed"},
        )
        assert moved.status_code == 200
        assert moved.json()["status"] == "READY_FOR_PRODUCTION"
        invalid = client.post(
            f"/api/v1/seller/print-jobs/{job_id}/transition",
            headers=headers,
            json={"to_status": "DELIVERED"},
        )
        assert invalid.status_code == 409
        problem = client.post(
            f"/api/v1/seller/print-jobs/{job_id}/problems",
            headers=headers,
            json={"note": "The exported artwork has an unexpected crop mark."},
        )
        assert problem.status_code == 201
        second_problem = client.post(
            f"/api/v1/seller/print-jobs/{job_id}/problems",
            headers=headers,
            json={"note": "The replacement export also needs a bleed review."},
        )
        assert second_problem.status_code == 201
        with sessions() as db:
            assert db.scalar(select(Notification).where(Notification.kind == "PRINT_JOB_PROBLEM"))
            assert db.scalar(select(AuditEvent).where(AuditEvent.action == "PRINT_JOB_PROBLEM_REPORTED"))
            assert len(list(db.scalars(select(PrintJobEvent).where(PrintJobEvent.print_job_id == job_id)))) == 4
            assert len(list(db.scalars(select(EmailDelivery).where(
                EmailDelivery.template == "admin_fulfilment_issue"
            )))) == 2
    settings.local_upload_dir = previous
