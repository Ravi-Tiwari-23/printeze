from sqlalchemy import select
from test_saved_designs import authenticate, document

from app.models import CartItem, Order, OrderItem

pytest_plugins = ("test_saved_designs",)


def test_claim_design_repricing_snapshot_and_development_intent(design_client) -> None:
    client, sessions, identities = design_client
    cart = client.post("/api/v1/carts").json()
    headers = {**authenticate(client, identities[1]), "X-Cart-Token": cart["token"]}
    assert client.post("/api/v1/cart/claim", headers=headers).status_code == 200
    design = client.post("/api/v1/designs", headers=headers,
                         json={"name": "Checkout design", "document": document(identities["product_id"])}).json()
    added = client.post("/api/v1/cart/items", headers=headers,
                        json={"product_id": identities["product_id"], "quantity": 2,
                              "saved_design_id": design["id"], "customization": {}})
    assert added.status_code == 201
    assert client.get("/api/v1/cart", headers=headers).json()["items"][0]["saved_design_id"] == design["id"]
    with sessions.begin() as db:
        db.scalar(select(CartItem)).unit_price = 1
    order = client.post("/api/v1/orders", headers=headers, json={
        "name": "Customer 1", "email": "customer1@example.com", "phone": "9876543210",
        "address": "14 College Road, Malviya Nagar", "city": "Jaipur", "postcode": "302001",
    })
    assert order.status_code == 201
    assert order.json()["payment_intent"]["provider"] == "development"
    assert order.json()["payment_intent"]["development_only"] is True
    with sessions() as db:
        stored = db.scalar(select(Order))
        line = db.scalar(select(OrderItem))
        assert stored.status == "awaiting_payment"
        assert stored.payment_status == "REQUIRES_CONFIRMATION"
        assert line.saved_design_id == design["id"]
        assert line.unit_price == 299
        assert line.pricing_snapshot["total"] == 598


def test_unverified_customer_and_wrong_owner_design_are_blocked(design_client) -> None:
    client, sessions, identities = design_client
    first_headers = authenticate(client, identities[1])
    design = client.post("/api/v1/designs", headers=first_headers,
                         json={"name": "Private", "document": document(identities["product_id"])}).json()
    cart = client.post("/api/v1/carts").json()
    second_headers = {**authenticate(client, identities[2]), "X-Cart-Token": cart["token"]}
    assert client.post("/api/v1/cart/claim", headers=second_headers).status_code == 200
    denied = client.post("/api/v1/cart/items", headers=second_headers,
                         json={"product_id": identities["product_id"], "quantity": 1,
                               "saved_design_id": design["id"], "customization": {}})
    assert denied.status_code == 422
    with sessions.begin() as db:
        from app.models import User
        db.get(User, identities[2]["id"]).email_verified = False
    another = client.post("/api/v1/carts").json()
    second_headers["X-Cart-Token"] = another["token"]
    assert client.post("/api/v1/cart/claim", headers=second_headers).status_code == 403
