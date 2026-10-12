from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import select
from test_saved_designs import authenticate, document

from app.auth.security import token_digest
from app.core.config import settings
from app.fulfillment.confirmation import VerifiedPaymentEvent, confirm_payment
from app.models import (
    AuthSession,
    EmailDelivery,
    PrintJob,
    Product,
    SavedDesign,
    SellerProfile,
    User,
)

pytest_plugins = ("test_saved_designs",)


def test_campus_prints_customer_order_seller_and_admin_scenario(design_client) -> None:
    client, sessions, identities = design_client
    with sessions.begin() as db:
        seller = User(
            email="campus@example.com", password_digest="unused", role="SELLER",
            email_verified=True, status="ACTIVE",
        )
        seller.seller_profile = SellerProfile(
            owner_name="Asha", mobile="9876543210", shop_name="Campus Prints",
            shop_description="Campus merchandise and event printing", shop_address="College Road",
            city="Jaipur", state="Rajasthan", pin_code="302001", years_experience="YEARS_6_10",
            business_type="Proprietorship", requested_category_slugs=["shirts"], status="ACTIVE",
        )
        db.add(seller)
        db.flush()
        seller_id = seller.id
        db.add(AuthSession(
            user_id=seller.id, token_digest=token_digest("campus-session"),
            csrf_digest=token_digest("campus-csrf"), session_version=1,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        ))
        product = db.get(Product, identities["product_id"])
        product.seller_id = seller.id
        product.status = "PUBLISHED"
        product.bulk_available = True

    cart = client.post("/api/v1/carts").json()
    customer_headers = {**authenticate(client, identities[1]), "X-Cart-Token": cart["token"]}
    assert client.post("/api/v1/cart/claim", headers=customer_headers).status_code == 200
    design = client.post(
        "/api/v1/designs", headers=customer_headers,
        json={"name": "Campus launch shirt", "document": document(identities["product_id"])},
    ).json()
    added = client.post(
        "/api/v1/cart/items", headers=customer_headers,
        json={"product_id": identities["product_id"], "quantity": 25,
              "saved_design_id": design["id"], "customization": {}},
    )
    assert added.status_code == 201, added.text
    order = client.post("/api/v1/orders", headers=customer_headers, json={
        "name": "Customer 1", "email": "customer1@example.com", "phone": "9876543210",
        "address": "14 College Road", "city": "Jaipur", "postcode": "302001",
    })
    assert order.status_code == 201

    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        with sessions() as db:
            result = confirm_payment(db, VerifiedPaymentEvent(
                event_id="campus-paid-1", payment_intent_id=order.json()["payment_intent"]["id"],
                status="PAID", signature_verified=True,
            ))
        assert result.confirmed and len(result.print_job_ids) == 1
        with sessions() as db:
            job = db.get(PrintJob, result.print_job_ids[0])
            assert job.seller_id == seller_id and job.quantity == 25
            assert db.get(SavedDesign, design["id"]).status == "ORDERED"
            assert {delivery.template for delivery in db.scalars(select(EmailDelivery))} >= {
                "customer_order_confirmation", "seller_new_order", "admin_order_confirmation"
            }

        client.cookies.set("printeze_session", "campus-session")
        seller_jobs = client.get("/api/v1/seller/print-jobs")
        assert seller_jobs.status_code == 200
        assert seller_jobs.json()["items"][0]["id"] == result.print_job_ids[0]
        admin_jobs = client.get(
            f"/api/v1/admin/print-jobs?seller_id={seller_id}",
            headers={"X-Admin-Key": "local-development-admin"},
        )
        assert admin_jobs.status_code == 200
        assert admin_jobs.json()["items"][0]["seller_name"] == "Campus Prints"
    settings.local_upload_dir = previous
