from test_seller_products import authenticate, payload

pytest_plugins = ("test_seller_products",)


def test_public_product_requires_published_product_and_active_seller(product_client) -> None:
    client, _sessions, identities = product_client
    headers = authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["approved_category"])
    ).json()
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404
    client.post(f"/api/v1/seller/products/{product['id']}/submit", headers=headers)
    client.post(f"/api/v1/admin/seller-products/{product['id']}/approve",
                headers={"X-Admin-Key": "local-development-admin"})
    public = client.get(f"/api/v1/products/{product['slug']}")
    assert public.status_code == 200
    assert public.json()["seller"] == {"id": identities[1]["id"], "shop_name": "Shop 1",
                                        "city": "Jaipur", "state": "Rajasthan", "shop_logo_url": None}
    client.post(f"/api/v1/admin/sellers/{identities[1]['id']}/suspend",
                headers={"X-Admin-Key": "local-development-admin"}, json={"reason": "Quality review"})
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404
