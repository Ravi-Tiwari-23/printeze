from app.models import Product


def is_demo_product(product: Product) -> bool:
    """Development seed sellers use a reserved email domain, not a public SKU/name."""
    return product.is_demo or bool(product.seller and product.seller.email.lower().endswith("@demo.printeze.shop"))
