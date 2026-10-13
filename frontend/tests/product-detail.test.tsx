import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { MarketplaceProductDetail } from "../components/marketplace/product-detail";
import type { Product } from "../lib/types";

const product: Product = { id: "p1", slug: "team-shirt", name: "Team shirt", description: "Premium team shirt", short_description: "Printed for teams", starting_price: 599, category_name: "Apparel", customizable: true, bulk_available: true, featured: false, preview_kind: "shirt", options: [], media: [{ url: "/images/products/shirt.png", alt: "Shirt", role: "Front" }], mockups: [{ id: "m1", variant_id: null, view: "Front", colour: "Navy", image_url: "/images/products/shirt.png", sort_order: 0 }, { id: "m2", variant_id: null, view: "Back", colour: "Navy", image_url: "/images/products/shirt-detail.png", sort_order: 1 }], tags: [], collections: [], customization_config: {}, price_tiers: [{ min_quantity: 10, max_quantity: 24, unit_price: 499, label: "Team" }], gift_options: {}, quote_threshold: 500, variants: [{ id: "v1", sku: "NAVY-M", colour: "Navy", size: "M", material: "Cotton", price_adjustment: 0, stock_quantity: 5, active: true }], seller: { id: "s1", shop_name: "Jaipur Prints", city: "Jaipur", state: "Rajasthan" } };

describe("marketplace product detail", () => {
  it("shows seller, gallery, variants, pricing, delivery and purchase journeys", () => {
    const html = renderToStaticMarkup(<MarketplaceProductDetail product={product} related={[{ ...product, id: "p2", slug: "polo", name: "Polo" }]} />);
    for (const text of ["Jaipur Prints", "Back", "Navy / M / Cotton", "Delivery PIN code", "Customise this product", "Request bulk quote", "Quantity pricing", "Specifications", "No verified reviews yet", "Customer questions", "Related products"]) assert.match(html, new RegExp(text));
    assert.match(html, /products\/team-shirt\/customize/);
    assert.match(html, /customize\?variant=v1/);
  });
  it("crops catalogue sheets in the gallery and uses an honest missing-photo state", () => {
    const crop = { x: .25, y: .25, width: .25, height: .25 };
    const html = renderToStaticMarkup(<MarketplaceProductDetail product={{ ...product, mockups: [], media: [{url:"/images/products/catalog-sheet-core.png",alt:"Team shirt",role:"Front",crop}] }}/>);
    assert.match(html, /catalogue-image-frame/);
    assert.match(html, /scale\(4, /);
    assert.match(html, /translate\(-25%, /);
    const missing = renderToStaticMarkup(<MarketplaceProductDetail product={{...product,mockups:[],media:[]}}/>);
    assert.match(missing, /Team shirt image unavailable/);
    assert.doesNotMatch(missing, /catalog-sheet-core/);
  });
});
