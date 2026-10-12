from test_saved_designs import authenticate
from test_seller_products import authenticate as seller_authenticate
from test_seller_products import payload

from app.models import Cart, Order, OrderItem, PrintJob, PrintJobEvent, Product

pytest_plugins = ("test_saved_designs", "test_seller_products")


def test_customer_order_history_is_owned_and_tracks_fulfilment(design_client) -> None:
    client, sessions, identities = design_client
    with sessions.begin() as db:
        cart = Cart(customer_id=identities[1]["id"], token_hash="customer-order-history")
        db.add(cart)
        db.flush()
        order = Order(
            cart_id=cart.id, customer_id=identities[1]["id"], status="confirmed",
            customer={"name": "Customer 1", "address": "College Road", "city": "Jaipur", "postcode": "302001"},
            total="598.00", payment_status="PAID",
        )
        db.add(order)
        db.flush()
        item = OrderItem(
            order_id=order.id, product_id=identities["product_id"], quantity=2,
            unit_price="299.00", snapshot={"name": "Saved shirt"}, pricing_snapshot={"total": "598.00"},
        )
        db.add(item)
        db.flush()
        job = PrintJob(
            order_id=order.id, order_item_id=item.id, product_id=identities["product_id"],
            quantity=2, product_snapshot=item.snapshot, pricing_snapshot=item.pricing_snapshot,
            design_snapshot={}, status="IN_PRODUCTION",
        )
        db.add(job)
        db.flush()
        db.add(PrintJobEvent(print_job_id=job.id, from_status="READY_FOR_PRODUCTION",
                             to_status="IN_PRODUCTION", actor_type="SELLER"))
        order_id = order.id

    authenticate(client, identities[1])
    listing = client.get("/api/v1/account/orders")
    assert listing.status_code == 200
    assert listing.json()["items"][0]["fulfilment"][0]["status"] == "IN_PRODUCTION"
    detail = client.get(f"/api/v1/account/orders/{order_id}")
    assert detail.json()["delivery"]["city"] == "Jaipur"
    assert detail.json()["timeline"][0]["status"] == "IN_PRODUCTION"

    authenticate(client, identities[2])
    assert client.get(f"/api/v1/account/orders/{order_id}").status_code == 404


def test_public_storefront_lists_only_active_seller_published_products(product_client) -> None:
    client, sessions, identities = product_client
    headers = seller_authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products", headers=headers,
        json=payload(identities["approved_category"], "campus-store-shirt"),
    ).json()
    assert client.post(f"/api/v1/seller/products/{product['id']}/submit", headers=headers).status_code == 200
    assert client.post(
        f"/api/v1/admin/seller-products/{product['id']}/approve",
        headers={"X-Admin-Key": "local-development-admin"},
    ).status_code == 200
    response = client.get(f"/api/v1/stores/{identities[1]['id']}")
    assert response.status_code == 200
    assert response.json()["seller"]["shop_name"] == "Shop 1"
    assert [item["slug"] for item in response.json()["products"]] == ["campus-store-shirt"]
    with sessions.begin() as db:
        db.get(Product, product["id"]).status = "ARCHIVED"
    assert client.get(f"/api/v1/stores/{identities[1]['id']}").json()["products"] == []
