from decimal import Decimal

from sqlalchemy import select

from app.auth.security import hash_password
from app.core.config import settings
from app.core.database import SessionLocal
from app.marketplace.taxonomy import ensure_category_taxonomy
from app.models import (
    BulkPriceTier,
    BulkSolution,
    Category,
    PrintArea,
    Product,
    ProductCollection,
    ProductImage,
    ProductMockup,
    ProductVariant,
    Promotion,
    SellerCategory,
    SellerProfile,
    User,
)

DEMO_PASSWORD = "DemoSeller2026!"
DEMO_SELLERS = [
    {"shop_name": "Printezy Official", "email": "official@demo.printeze.shop", "owner": "Printezy Team", "city": "Jaipur", "description": "Official Printezy.shop products and production-ready print essentials."},
    {"shop_name": "Campus Prints", "email": "campus@demo.printeze.shop", "owner": "Asha Sharma", "city": "Jaipur", "description": "Campus merchandise, event apparel and student identity printing."},
    {"shop_name": "PrintCraft Studio", "email": "studio@demo.printeze.shop", "owner": "Kabir Mehta", "city": "Udaipur", "description": "Personalised gifts, drinkware and carefully finished custom products."},
    {"shop_name": "Corporate Print Hub", "email": "corporate@demo.printeze.shop", "owner": "Naina Kapoor", "city": "Gurugram", "description": "Corporate merchandise, team uniforms and marketing print at scale."},
]

IMAGES = {
    "mug": "/images/products/mug.png", "shirt": "/images/products/shirt.png",
    "cap": "/images/products/cap.png", "id-card": "/images/products/id-card.png",
    "magazine": "/images/products/magazine.png", "flyer": "/images/products/flyer.png",
}

CATALOG_SHEETS = {
    "core": "/images/products/catalog-sheet-core.png",
    "specialty": "/images/products/catalog-sheet-specialty.png",
}


def catalogue_photo(order: int) -> dict:
    """Return the source sheet and normalized cell crop for one catalogue item."""
    if order < 16:
        key, columns, rows, position = "core", 4, 4, order
    else:
        key, columns, rows, position = "specialty", 4, 3, order - 16
    return {
        "url": CATALOG_SHEETS[key],
        "crop": {
            "x": (position % columns) / columns,
            "y": (position // columns) / rows,
            "width": 1 / columns,
            "height": 1 / rows,
        },
    }

OPTIONS = {
    "mug": [
        {"name": "Mug Style", "values": ["White Ceramic", "Black Mug", "Magic Mug", "Color Handle"]},
        {"name": "Capacity", "values": ["325 ml", "450 ml"]},
        {"name": "Print Area", "values": ["Front", "Opposite Side", "Full Wrap"]},
    ],
    "shirt": [
        {"name": "Fit", "values": ["Regular", "Unisex", "Oversized"]},
        {"name": "Material", "values": ["Cotton", "Premium Cotton", "Dry Fit"]},
        {"name": "GSM", "values": ["180", "200", "240"]},
        {"name": "Size", "values": ["S", "M", "L", "XL", "XXL"]},
        {"name": "Print Method", "values": ["DTF", "DTG", "Screen Print", "Embroidery"]},
        {"name": "Placement", "values": ["Front Center", "Left Chest", "Back", "Front + Back"]},
    ],
    "cap": [
        {"name": "Style", "values": ["Baseball Cap", "Trucker Cap", "Premium Cap"]},
        {"name": "Placement", "values": ["Front", "Side", "Back"]},
        {"name": "Method", "values": ["Printed", "Embroidery"]},
    ],
    "id-card": [
        {"name": "Card Type", "values": ["PVC", "Smart-style Visual"]},
        {"name": "Orientation", "values": ["Horizontal", "Vertical"]},
        {"name": "Accessory", "values": ["Card Only", "Lanyard", "Clip + Holder"]},
    ],
    "magazine": [
        {"name": "Size", "values": ["A4", "A5"]}, {"name": "Pages", "values": ["32", "48", "64", "96"]},
        {"name": "Paper", "values": ["90 GSM", "130 GSM", "170 GSM"]},
        {"name": "Inside Print", "values": ["Color", "Black & White"]},
        {"name": "Cover", "values": ["Matte", "Glossy"]},
        {"name": "Binding", "values": ["Staple", "Perfect Binding"]},
    ],
    "flyer": [
        {"name": "Size", "values": ["A4", "A5", "A6", "DL"]},
        {"name": "Sides", "values": ["Single Side", "Double Side"]},
        {"name": "Paper", "values": ["130 GSM", "170 GSM", "250 GSM"]},
        {"name": "Finish", "values": ["Matte", "Gloss"]},
        {"name": "Print", "values": ["Color", "Black & White"]},
    ],
}

CUSTOMIZATION = {
    "mug": {"modes": ["TEXT", "PHOTO", "LOGO", "ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Front", "Opposite Side", "Full Wrap"]},
    "shirt": {"modes": ["TEXT", "PHOTO", "LOGO", "ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Front Center", "Left Chest", "Back", "Full Front", "Full Back"]},
    "cap": {"modes": ["TEXT", "LOGO", "ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Front", "Side", "Back"]},
    "id-card": {"modes": ["TEXT", "PHOTO", "LOGO", "ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Full Card"]},
    "magazine": {"modes": ["ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Full Print Area"]},
    "flyer": {"modes": ["ARTWORK_UPLOAD", "DESIGN_SERVICE"], "positions": ["Front", "Back", "Full Print Area"]},
}
for config in CUSTOMIZATION.values():
    config.update({
        "allow_text": "TEXT" in config["modes"], "allow_photo": "PHOTO" in config["modes"],
        "allow_logo": "LOGO" in config["modes"], "allow_artwork_upload": "ARTWORK_UPLOAD" in config["modes"],
        "allow_design_service": True, "design_service_fee": 299, "max_upload_mb": 20,
        "allowed_file_types": ["PNG", "JPG", "PDF"], "proof_approval_required": True,
    })

TIERS = {
    "shirt": [(1, 9, 399), (10, 24, 349), (25, 49, 319), (50, 99, 289), (100, 499, 249)],
    "mug": [(1, 9, 249), (10, 24, 219), (25, 49, 199), (50, 99, 179), (100, 499, 159)],
    "cap": [(1, 9, 299), (10, 24, 269), (25, 49, 239), (50, 99, 219), (100, 499, 189)],
    "id-card": [(1, 24, 90), (25, 99, 70), (100, 499, 55), (500, 999, 42)],
    "magazine": [(1, 24, 120), (25, 99, 90), (100, 499, 68), (500, 999, 52)],
    "flyer": [(50, 99, 8), (100, 249, 6), (250, 499, 4.5), (500, 999, 3.2), (1000, 4999, 2.2)],
}


def tiers(kind: str) -> list[dict]:
    return [{"min_quantity": low, "max_quantity": high, "unit_price": price, "label": f"{low}-{high}"} for low, high, price in TIERS[kind]]


def product(category: str, category_slug: str, name: str, slug: str, description: str, price: float, kind: str, tags: list[str], collections: list[str], featured: bool = False) -> dict:
    return {"category": category, "category_slug": category_slug, "name": name, "slug": slug, "description": description, "price": Decimal(str(price)), "kind": kind, "tags": tags, "collections": collections, "featured": featured}


PRODUCTS = [
    product("Drinkware", "drinkware", "White Ceramic Mug", "custom-mug", "A bright ceramic canvas for names, photographs and thoughtful messages.", 249, "mug", ["mug", "birthday gift", "photo gift", "drinkware"], ["for-me", "birthday", "gifts"], True),
    product("Drinkware", "drinkware", "Black Mug", "black-mug", "A deep black mug made for bold artwork and premium gifting.", 299, "mug", ["black mug", "gift", "office"], ["gifts", "corporate"], True),
    product("Drinkware", "drinkware", "Color Handle Mug", "color-handle-mug", "A playful color-accent mug for celebrations and everyday moments.", 279, "mug", ["color mug", "birthday", "friends"], ["birthday", "gifts"]),
    product("Drinkware", "drinkware", "Magic Mug", "magic-mug", "A heat-reveal mug that turns a personal message into a surprise.", 399, "mug", ["magic mug", "surprise gift", "anniversary"], ["anniversary", "gifts"]),
    product("Apparel", "apparel", "Regular Cotton T-Shirt", "custom-t-shirt", "Reliable everyday cotton with a smooth surface for personal and team prints.", 399, "shirt", ["t shirt", "tee", "team", "college fest"], ["for-me", "events", "bulk"], True),
    product("Apparel", "apparel", "Premium Cotton T-Shirt", "premium-cotton-t-shirt", "A denser, softer cotton tee for elevated merchandise and gifts.", 549, "shirt", ["premium t shirt", "gift", "merchandise"], ["gifts", "corporate"]),
    product("Apparel", "apparel", "Oversized T-Shirt", "oversized-t-shirt", "Relaxed streetwear proportions ready for front or back artwork.", 649, "shirt", ["oversized", "youth", "creator"], ["for-me", "college"]),
    product("Apparel", "apparel", "Polo T-Shirt", "custom-polo-t-shirt", "Smart branded polos for teams, events and customer-facing staff.", 699, "shirt", ["polo", "company uniform", "corporate"], ["corporate", "bulk"], True),
    product("Headwear", "headwear", "Classic Cap", "custom-cap", "An easy everyday cap for names, club marks and compact logos.", 299, "cap", ["cap", "hat", "sports team"], ["for-me", "events"], True),
    product("Headwear", "headwear", "Premium Cap", "premium-cap", "Structured premium headwear designed for crisp embroidery.", 449, "cap", ["premium cap", "embroidered cap", "company"], ["corporate", "bulk"]),
    product("ID Cards & Badges", "id-cards", "PVC ID Card", "id-cards", "Durable full-color identity cards for people, teams and institutions.", 90, "id-card", ["school id card", "employee id", "student id"], ["school", "corporate", "bulk"], True),
    product("ID Cards & Badges", "id-cards", "ID Card + Lanyard Combo", "id-lanyard-combo", "A ready-to-wear identity set with card, holder and coordinated lanyard.", 149, "id-card", ["lanyard", "conference badge", "school id"], ["school", "events", "bulk"]),
    product("Print", "print", "A4 Magazine", "a4-magazine", "Full-size magazine printing for catalogues, reports and editorial work.", 120, "magazine", ["a4 magazine", "catalogue", "report"], ["print", "corporate"]),
    product("Print", "print", "A5 Magazine", "magazine-printing", "Compact magazine printing with flexible paper, cover and binding choices.", 90, "magazine", ["a5 magazine", "booklet", "college magazine"], ["print", "school"], True),
    product("Marketing Print", "marketing-print", "A5 Flyer", "pamphlet-printing", "Clear, economical campaign print for menus, events and local promotion.", 6, "flyer", ["a5 flyer", "pamphlet", "marketing campaign"], ["marketing", "bulk"], True),
    product("Marketing Print", "marketing-print", "A4 Flyer", "a4-flyer", "A larger format for product launches, information sheets and event promotion.", 8, "flyer", ["a4 flyer", "event", "launch"], ["marketing", "events"]),
    product("Marketing Print", "marketing-print", "Tri-fold Brochure", "tri-fold-brochure", "A polished folded brochure for services, menus and company introductions.", 14, "flyer", ["brochure", "restaurant", "company profile"], ["marketing", "corporate"]),
    product("Personalised Gifts", "gifts", "Birthday Mug", "birthday-mug", "A cheerful personal mug created around their name and birthday message.", 299, "mug", ["birthday gift", "photo mug", "friend"], ["birthday", "gifts"]),
    product("Personalised Gifts", "gifts", "Couple Mug Set", "couple-mug-set", "A coordinated pair for anniversaries, weddings and shared milestones.", 549, "mug", ["couple gift", "anniversary", "wedding"], ["anniversary", "wedding", "gifts"]),
    product("Personalised Gifts", "gifts", "Photo Mug", "photo-mug", "Turn a favourite photograph into an everyday keepsake.", 329, "mug", ["photo gift", "family", "thank you"], ["gifts", "family"]),
    product("Personalised Gifts", "gifts", "Personalized T-Shirt", "personalized-t-shirt", "A one-off tee for birthdays, farewells and personal statements.", 449, "shirt", ["gift t shirt", "birthday", "farewell"], ["gifts", "birthday", "farewell"]),
    product("Personalised Gifts", "gifts", "Gift Combo", "personalized-gift-combo", "A coordinated mug, tee and message card packed as one thoughtful gift.", 999, "mug", ["gift combo", "employee gift", "birthday"], ["gifts", "corporate"]),
    product("Bulk Solutions", "bulk", "School ID Card Pack", "school-id-card-pack", "A managed ID card and lanyard solution for complete student batches.", 55, "id-card", ["school id cards", "student data", "institution"], ["school", "bulk"]),
    product("Bulk Solutions", "bulk", "College Fest T-Shirts", "college-fest-t-shirts", "Size-managed event tees for organising teams, volunteers and participants.", 289, "shirt", ["college fest", "event t shirts", "bulk shirts"], ["college", "events", "bulk"]),
    product("Bulk Solutions", "bulk", "Corporate Polo T-Shirts", "corporate-polo-t-shirts", "Consistent team polos with logo placement and size distribution support.", 499, "shirt", ["corporate polo", "uniform", "team branding"], ["corporate", "bulk"]),
    product("Bulk Solutions", "bulk", "Employee Welcome Kit", "employee-welcome-kit", "A configurable onboarding kit with apparel, drinkware, ID and stationery.", 1499, "shirt", ["onboarding", "employee kit", "corporate gift"], ["corporate", "bulk"]),
    product("Bulk Solutions", "bulk", "Event Merchandise Kit", "event-merchandise-kit", "A coordinated bundle for registrations, teams, speakers and attendee gifts.", 1299, "cap", ["event kit", "conference", "merchandise"], ["events", "bulk"]),
]

COLLECTIONS = [
    ("birthday", "Birthday Gifts", "occasion", "Personal touches for a day worth celebrating.", ["birthday-mug", "personalized-t-shirt", "photo-mug"]),
    ("anniversary", "Anniversary Gifts", "occasion", "Shared keepsakes for couples and milestones.", ["couple-mug-set", "photo-mug"]),
    ("for-friends", "For Friends", "recipient", "Fun, useful gifts shaped around your friendship.", ["birthday-mug", "custom-cap", "personalized-t-shirt"]),
    ("for-employees", "For Employees", "recipient", "Welcoming and appreciative branded gifts.", ["employee-welcome-kit", "custom-polo-t-shirt", "black-mug"]),
    ("schools-colleges", "Schools & Colleges", "organisation", "Identity, events and print for learning communities.", ["school-id-card-pack", "college-fest-t-shirts", "magazine-printing"]),
    ("companies-startups", "Companies & Startups", "organisation", "Brand-ready essentials for teams and customers.", ["corporate-polo-t-shirts", "employee-welcome-kit", "tri-fold-brochure"]),
]

BULK_SOLUTIONS = [
    ("startup-welcome-kit", "Startup Welcome Kit", "A coordinated first-day kit for growing teams.", "Companies & Startups", [{"name": "T-Shirt", "quantity": 1}, {"name": "Mug", "quantity": 1}, {"name": "Notebook", "quantity": 1}, {"name": "ID Card", "quantity": 1}]),
    ("school-event-kit", "School Event Kit", "Everything needed for a clear, coordinated school event.", "Schools & Colleges", [{"name": "House T-Shirt", "quantity": 1}, {"name": "ID Card + Lanyard", "quantity": 1}, {"name": "Certificate", "quantity": 1}]),
    ("college-fest-kit", "College Fest Kit", "Merchandise and identity pieces for organisers and attendees.", "Schools & Colleges", [{"name": "Event T-Shirt", "quantity": 1}, {"name": "ID Badge", "quantity": 1}, {"name": "Poster", "quantity": 1}]),
    ("corporate-event-kit", "Corporate Event Kit", "A professional event bundle for teams and speakers.", "Companies & Startups", [{"name": "Polo T-Shirt", "quantity": 1}, {"name": "Cap", "quantity": 1}, {"name": "Notebook", "quantity": 1}, {"name": "Bottle", "quantity": 1}]),
    ("marketing-launch-kit", "Marketing Launch Kit", "A print mix for launches, counters and local campaigns.", "Retail & Marketing", [{"name": "Flyers", "quantity": 500}, {"name": "Brochures", "quantity": 100}, {"name": "Business Cards", "quantity": 100}]),
]


def seed() -> None:
    if settings.app_env.lower() != "development":
        raise RuntimeError("Demo marketplace seed is allowed only when APP_ENV=development.")
    with SessionLocal.begin() as db:
        category_map = ensure_category_taxonomy(db)
        for item in PRODUCTS:
            slug = item["category_slug"]
            category = category_map.get(slug) or db.scalar(select(Category).where(Category.slug == slug))
            if category is None:
                category = Category(name=item["category"], slug=slug)
                db.add(category)
                db.flush()
            category_map[slug] = category
        sellers: list[User] = []
        for seller_data in DEMO_SELLERS:
            seller = db.scalar(select(User).where(User.email == seller_data["email"]))
            if seller is None:
                seller = User(
                    email=seller_data["email"], password_digest=hash_password(DEMO_PASSWORD),
                    role="SELLER", email_verified=True, status="ACTIVE",
                )
                seller.seller_profile = SellerProfile(
                    owner_name=seller_data["owner"], mobile="9876543210",
                    shop_name=seller_data["shop_name"], shop_description=seller_data["description"],
                    shop_address=f"Demo production studio, {seller_data['city']}",
                    city=seller_data["city"], state="Rajasthan" if seller_data["city"] != "Gurugram" else "Haryana",
                    pin_code="302001" if seller_data["city"] == "Jaipur" else "313001",
                    years_experience="YEARS_6_10", business_type="Proprietorship",
                    requested_category_slugs=[], status="ACTIVE",
                )
                db.add(seller)
                db.flush()
            sellers.append(seller)
        for order, item in enumerate(PRODUCTS):
            record = db.scalar(select(Product).where(Product.slug == item["slug"]))
            if record is None:
                record = Product(slug=item["slug"])
                db.add(record)
            kind = item["kind"]
            record.seller_id = sellers[order % len(sellers)].id
            record.is_demo = True
            record.category_id = category_map[item["category_slug"]].id
            record.name, record.description = item["name"], item["description"]
            record.starting_price, record.preview_kind = item["price"], kind
            record.options = OPTIONS[kind]
            record.media = [{"url": IMAGES[kind], "alt": f"{item['name']} product view", "role": "Front"}]
            if kind in {"mug", "shirt"}:
                record.media += [
                    {"url": f"/images/products/{kind}-detail.png", "alt": f"{item['name']} material and print detail", "role": "Detail"},
                    {"url": f"/images/products/{kind}-lifestyle.png", "alt": f"{item['name']} lifestyle view", "role": "Lifestyle"},
                ]
            record.media[0].update(catalogue_photo(order))
            record.tags, record.collections = item["tags"], item["collections"]
            record.customization_config, record.price_tiers = CUSTOMIZATION[kind], tiers(kind)
            record.gift_options = {"enabled": True, "packaging": ["Standard", "Premium Gift Box"], "scheduled_delivery": True}
            record.quote_threshold = 5000 if kind == "flyer" else 500
            record.customizable = record.bulk_available = record.active = True
            record.allow_single_order = True
            record.gift_suitable = True
            record.business_suitable = True
            record.short_description = item["description"]
            record.sku = f"PRZ-{item['slug'].upper()}"
            record.status = "PUBLISHED"
            record.featured, record.sort_order = item["featured"], order
            if not record.images:
                record.images = [
                    ProductImage(
                        url=image["url"],
                        alt=image["alt"],
                        role=image["role"],
                        crop=image.get("crop", {}),
                        sort_order=image_order,
                        is_primary=image_order == 0,
                    )
                    for image_order, image in enumerate(record.media)
                ]
            else:
                primary = next((image for image in record.images if image.is_primary), record.images[0])
                primary.url = record.media[0]["url"]
                primary.alt = record.media[0]["alt"]
                primary.crop = record.media[0]["crop"]
            if not record.bulk_tiers:
                record.bulk_tiers = [BulkPriceTier(**tier) for tier in record.price_tiers]
            if not record.print_areas:
                record.print_areas = [
                    PrintArea(
                        name=name,
                        code=name.lower().replace(" + ", "-").replace(" ", "-"),
                        description=f"Printable {name.lower()} area",
                        position={"left": 35, "top": 32, "width": 30, "height": 30},
                    )
                    for name in record.customization_config.get("positions", [])
                ]
            if not record.variants:
                record.variants = [
                    ProductVariant(
                        sku=f"{record.sku}-DEFAULT",
                        colour="White" if kind in {"mug", "shirt", "id-card", "magazine", "flyer"} else "Black",
                        size="Standard",
                        material={"mug": "Ceramic", "shirt": "Cotton", "cap": "Cotton twill", "id-card": "PVC", "magazine": "Paper", "flyer": "Paper"}[kind],
                        stock_quantity=0,
                    )
                ]
            if not record.mockups:
                record.mockups = [
                    ProductMockup(view="Front", colour=record.variants[0].colour,
                                   image_url=record.media[0]["url"], sort_order=0),
                    ProductMockup(view="Back", colour=record.variants[0].colour,
                                   image_url=record.media[min(1, len(record.media) - 1)]["url"], sort_order=1),
                ]
        db.flush()
        for seller in sellers:
            seller_products = list(db.scalars(select(Product).where(Product.seller_id == seller.id)))
            for category_id in {item.category_id for item in seller_products}:
                membership = db.scalar(select(SellerCategory).where(
                    SellerCategory.seller_id == seller.id, SellerCategory.category_id == category_id
                ))
                if membership is None:
                    db.add(SellerCategory(seller_id=seller.id, category_id=category_id,
                                          status="APPROVED"))
            promoted = seller_products[0]
            promotion = db.scalar(select(Promotion).where(
                Promotion.seller_id == seller.id, Promotion.product_id == promoted.id,
                Promotion.name == "Demo quantity saving",
            ))
            if promotion is None:
                db.add(Promotion(
                    seller_id=seller.id, product_id=promoted.id, name="Demo quantity saving",
                    code=None, discount_type="PERCENTAGE", value=Decimal(10),
                    min_quantity=2, stackable=False, active=True, priority=10,
                ))
        for order, (slug, name, kind, description, product_slugs) in enumerate(COLLECTIONS):
            record = db.scalar(select(ProductCollection).where(ProductCollection.slug == slug))
            if record is None:
                record = ProductCollection(slug=slug)
                db.add(record)
            record.name, record.kind, record.description = name, kind, description
            record.product_slugs = product_slugs
            record.image_url = IMAGES["mug" if kind in {"occasion", "recipient"} else "shirt"]
            record.active, record.sort_order = True, order
        for order, (slug, name, description, audience, items) in enumerate(BULK_SOLUTIONS):
            record = db.scalar(select(BulkSolution).where(BulkSolution.slug == slug))
            if record is None:
                record = BulkSolution(slug=slug)
                db.add(record)
            record.name, record.description, record.audience, record.items = name, description, audience, items
            record.active, record.sort_order = True, order
    print(f"Seeded {len(PRODUCTS)} products across {len(DEMO_SELLERS)} demo sellers, "
          f"{len(COLLECTIONS)} collections and {len(BULK_SOLUTIONS)} bulk solutions.")


if __name__ == "__main__":
    seed()
