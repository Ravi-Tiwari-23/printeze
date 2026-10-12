from test_seller_products import authenticate, payload

pytest_plugins = ("test_seller_products",)


def create_product(client, identities) -> tuple[dict, dict]:
    headers = authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["approved_category"])
    ).json()
    return product, headers


def test_variants_enforce_unique_sku_and_product_ownership(product_client) -> None:
    client, _sessions, identities = product_client
    product, headers = create_product(client, identities)
    variant_payload = {
        "sku": "TS-BLK-M", "colour": "Black", "size": "M", "material": "Cotton",
        "price_adjustment": "20.00", "stock_quantity": 12,
    }
    created = client.post(
        f"/api/v1/seller/products/{product['id']}/variants", headers=headers, json=variant_payload
    )
    assert created.status_code == 201
    assert created.json()["stock_quantity"] == 12
    assert client.post(
        f"/api/v1/seller/products/{product['id']}/variants", headers=headers, json=variant_payload
    ).status_code == 409

    other_headers = authenticate(client, identities[2])
    assert client.get(f"/api/v1/seller/products/{product['id']}/variants", headers=other_headers).status_code == 404


def test_mockups_validate_media_variant_and_appear_in_public_gallery(product_client) -> None:
    client, _sessions, identities = product_client
    product, headers = create_product(client, identities)
    variant = client.post(
        f"/api/v1/seller/products/{product['id']}/variants", headers=headers,
        json={"sku": "TS-RED-L", "colour": "Red", "size": "L", "material": "Cotton"},
    ).json()
    invalid = client.post(
        f"/api/v1/seller/products/{product['id']}/mockups", headers=headers,
        json={"view": "Front", "colour": "Red", "image_url": "/private/artwork.svg"},
    )
    assert invalid.status_code == 422
    for order, view in enumerate(("Front", "Back")):
        response = client.post(
            f"/api/v1/seller/products/{product['id']}/mockups", headers=headers,
            json={"variant_id": variant["id"], "view": view, "colour": "Red",
                  "image_url": f"/images/products/shirt-{view.lower()}.png", "sort_order": order},
        )
        assert response.status_code == 201

    client.post(f"/api/v1/seller/products/{product['id']}/submit", headers=headers)
    client.post(
        f"/api/v1/admin/seller-products/{product['id']}/approve",
        headers={"X-Admin-Key": "local-development-admin"},
    )
    public = client.get(f"/api/v1/products/{product['slug']}")
    assert [mockup["view"] for mockup in public.json()["mockups"]] == ["Front", "Back"]
