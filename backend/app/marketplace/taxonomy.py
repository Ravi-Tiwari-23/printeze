from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Category

CATEGORY_TAXONOMY: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "apparel": (
        "Apparel",
        [
            ("t-shirts", "T-shirts"),
            ("polo-t-shirts", "Polo T-shirts"),
            ("formal-shirts", "Formal shirts"),
            ("hoodies", "Hoodies"),
            ("sweatshirts", "Sweatshirts"),
            ("uniforms", "Uniforms"),
        ],
    ),
    "drinkware": (
        "Drinkware",
        [
            ("ceramic-mugs", "Ceramic mugs"),
            ("magic-mugs", "Magic mugs"),
            ("travel-mugs", "Travel mugs"),
            ("bottles", "Bottles"),
            ("tumblers", "Tumblers"),
        ],
    ),
    "paper-promotional-printing": (
        "Paper and promotional printing",
        [
            ("pamphlets", "Pamphlets"),
            ("flyers", "Flyers"),
            ("brochures", "Brochures"),
            ("posters", "Posters"),
            ("business-cards", "Business cards"),
            ("stickers", "Stickers"),
            ("catalogues", "Catalogues"),
            ("magazines", "Magazines"),
        ],
    ),
    "identification-products": (
        "Identification products",
        [
            ("id-cards", "ID cards"),
            ("lanyards", "Lanyards"),
            ("badges", "Badges"),
            ("name-plates", "Name plates"),
        ],
    ),
    "accessories-jewellery": (
        "Accessories and jewellery",
        [
            ("pendants", "Pendants"),
            ("bracelets", "Bracelets"),
            ("keychains", "Keychains"),
            ("custom-tags", "Custom tags"),
        ],
    ),
    "gifts": (
        "Gifts",
        [
            ("photo-frames", "Photo frames"),
            ("cushions", "Cushions"),
            ("photo-gifts", "Photo gifts"),
            ("gift-boxes", "Gift boxes"),
        ],
    ),
    "corporate-institutional": (
        "Corporate and institutional",
        [
            ("corporate-welcome-kits", "Corporate welcome kits"),
            ("school-merchandise", "School merchandise"),
            ("college-fest-merchandise", "College fest merchandise"),
            ("event-kits", "Event kits"),
            ("employee-merchandise", "Employee merchandise"),
        ],
    ),
}


def ensure_category_taxonomy(db: Session) -> dict[str, Category]:
    """Create or reconcile the stable seller-facing category hierarchy."""
    existing = {category.slug: category for category in db.scalars(select(Category)).all()}
    ordered: dict[str, Category] = {}

    for sort_order, (slug, (name, _children)) in enumerate(CATEGORY_TAXONOMY.items()):
        parent = existing.get(slug)
        if parent is None:
            parent = Category(name=name, slug=slug)
            db.add(parent)
            db.flush()
        parent.name = name
        parent.parent_id = None
        parent.active = True
        parent.sort_order = sort_order
        ordered[slug] = parent

    child_order = 0
    for parent_slug, (_name, children) in CATEGORY_TAXONOMY.items():
        for slug, name in children:
            child = existing.get(slug)
            if child is None:
                child = Category(name=name, slug=slug)
                db.add(child)
            child.name = name
            child.parent_id = ordered[parent_slug].id
            child.active = True
            child.sort_order = child_order
            child_order += 1
            ordered[slug] = child
    db.flush()
    return ordered
