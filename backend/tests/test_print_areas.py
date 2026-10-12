from test_seller_products import authenticate, payload

from app.marketplace.print_areas import validate_layer_bounds

pytest_plugins = ("test_seller_products",)


def geometry(code: str = "chest", view: str = "Front") -> dict:
    return {
        "name": "Chest", "code": code, "view": view,
        "position": {"left": 0.25, "top": 0.2, "width": 0.5, "height": 0.4},
        "physical_width": "280", "physical_height": "320", "unit": "mm",
        "target_dpi": 300, "bleed": "3", "safe_margin": "5",
    }


def create_product(client, identities) -> tuple[dict, dict]:
    headers = authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["approved_category"])
    ).json()
    return product, headers


def test_geometry_bounds_uniqueness_and_seller_ownership(product_client) -> None:
    client, _sessions, identities = product_client
    product, headers = create_product(client, identities)
    invalid = geometry()
    invalid["position"] = {"left": .8, "top": .2, "width": .5, "height": .4}
    assert client.post(
        f"/api/v1/seller/products/{product['id']}/print-areas", headers=headers, json=invalid
    ).status_code == 422
    created = client.post(
        f"/api/v1/seller/products/{product['id']}/print-areas", headers=headers, json=geometry()
    )
    assert created.status_code == 201
    assert client.post(
        f"/api/v1/seller/products/{product['id']}/print-areas", headers=headers, json=geometry()
    ).status_code == 409

    other_headers = authenticate(client, identities[2])
    assert client.get(
        f"/api/v1/seller/products/{product['id']}/print-areas", headers=other_headers
    ).status_code == 404
    assert validate_layer_bounds(created.json(), {"x": .3, "y": .3, "width": .2, "height": .1})
    assert not validate_layer_bounds(created.json(), {"x": .1, "y": .3, "width": .2, "height": .1})


def test_admin_template_can_only_copy_to_matching_owned_category(product_client) -> None:
    client, _sessions, identities = product_client
    product, headers = create_product(client, identities)
    template = client.post(
        "/api/v1/admin/print-area-templates",
        headers={"X-Admin-Key": "local-development-admin"},
        json={"category_id": identities["approved_category"], "name": "Shirt standard", "areas": [geometry()]},
    )
    assert template.status_code == 201
    available = client.get("/api/v1/seller/print-area-templates")
    assert available.json()[0]["name"] == "Shirt standard"
    copied = client.post(
        f"/api/v1/seller/print-area-templates/{template.json()['id']}/copy",
        headers=headers, json={"product_id": product["id"]},
    )
    assert copied.status_code == 201
    assert copied.json()[0]["code"] == "chest"
