from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from sqlalchemy import select
from test_saved_designs import authenticate

from app.core.config import settings
from app.fulfillment.confirmation import VerifiedPaymentEvent, confirm_payment, transition_job
from app.models import PaymentEvent, PrintJob, PrintJobEvent, Product, ProductVariant

pytest_plugins = ("test_saved_designs",)


def checkout_order(client, sessions, identities, quantity: int = 2) -> dict:
    with sessions.begin() as db:
        product = db.get(Product, identities["product_id"])
        product.track_inventory = True
        variant = ProductVariant(product_id=product.id, sku="CONFIRM-STOCK", stock_quantity=5, active=True)
        db.add(variant); db.flush()
        variant_id = variant.id
    cart = client.post("/api/v1/carts").json()
    headers = {**authenticate(client, identities[1]), "X-Cart-Token": cart["token"]}
    assert client.post("/api/v1/cart/claim", headers=headers).status_code == 200
    assert client.post("/api/v1/cart/items", headers=headers,
                       json={"product_id": identities["product_id"], "variant_id": variant_id,
                             "quantity": quantity, "customization": {}}).status_code == 201
    order = client.post("/api/v1/orders", headers=headers, json={
        "name": "Customer 1", "email": "customer1@example.com", "phone": "9876543210",
        "address": "14 College Road, Malviya Nagar", "city": "Jaipur", "postcode": "302001",
    })
    assert order.status_code == 201
    return {**order.json(), "variant_id": variant_id}


def test_confirmation_is_verified_inventory_safe_and_idempotent(design_client) -> None:
    client, sessions, identities = design_client
    order = checkout_order(client, sessions, identities)
    event = VerifiedPaymentEvent(event_id="provider-event-1", payment_intent_id=order["payment_intent"]["id"],
                                 status="PAID", signature_verified=True)
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        with sessions() as db:
            result = confirm_payment(db, event)
            assert result.confirmed and len(result.print_job_ids) == 1
        with sessions() as db:
            duplicate = confirm_payment(db, event)
            assert duplicate.duplicate and duplicate.print_job_ids == result.print_job_ids
            assert db.get(ProductVariant, order["variant_id"]).stock_quantity == 3
            assert len(list(db.scalars(select(PaymentEvent)))) == 1
            assert len(list(db.scalars(select(PrintJob)))) == 1
        settings.local_upload_dir = previous


def test_failed_or_unverified_event_does_not_confirm_and_transitions_are_enforced(design_client) -> None:
    client, sessions, identities = design_client
    order = checkout_order(client, sessions, identities, 1)
    with sessions() as db:
        result = confirm_payment(db, VerifiedPaymentEvent(event_id="bad", payment_intent_id=order["payment_intent"]["id"],
                                                          status="FAILED", signature_verified=False))
        assert not result.confirmed
        assert db.scalar(select(PaymentEvent)) is None
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        with sessions() as db:
            confirmed = confirm_payment(db, VerifiedPaymentEvent(event_id="good", payment_intent_id=order["payment_intent"]["id"],
                                                                   status="PAID", signature_verified=True))
        with sessions.begin() as db:
            job = db.get(PrintJob, confirmed.print_job_ids[0])
            transition_job(db, job, "READY_FOR_PRODUCTION", "ADMIN", "admin")
        with sessions.begin() as db:
            job = db.get(PrintJob, confirmed.print_job_ids[0])
            with pytest.raises(ValueError):
                transition_job(db, job, "DELIVERED", "SELLER", identities[1]["id"])
            assert len(list(db.scalars(select(PrintJobEvent).where(PrintJobEvent.print_job_id == job.id)))) == 2
        settings.local_upload_dir = previous
