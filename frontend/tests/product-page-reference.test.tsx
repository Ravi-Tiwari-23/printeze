import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { MarketplaceProductDetail } from "../components/marketplace/product-detail";
import type { Product } from "../lib/types";

const product: Product = {
  id: "mug-1", slug: "black-mug", name: "Black Mug", description: "Matte ceramic mug for everyday use.",
  short_description: "Matte ceramic mug", starting_price: 299, category_name: "Drinkware",
  customizable: true, bulk_available: true, featured: false, preview_kind: "mug", options: [],
  media: [
    { url: "/images/products/mug.png", alt: "Black mug front", role: "Front" },
    { url: "/images/products/mug-detail.png", alt: "Black mug detail", role: "Detail" },
  ],
  tags: [], collections: [], gift_options: {}, quote_threshold: 10, customization_config: {},
  price_tiers: [], specifications: { Material: "Ceramic", Capacity: "330 ml" },
  variants: [{ id: "v1", sku: "MUG-BLK", colour: "Black", size: "Standard", material: "Ceramic", price_adjustment: 0, stock_quantity: 4, active: true }],
};

describe("premium product reference layout", () => {
  it("shows a photographic thumbnail for each catalogue image and an explicit zoom control", () => {
    const html = renderToStaticMarkup(<MarketplaceProductDetail product={product} />);
    assert.match(html, /aria-label="Product gallery"/);
    assert.match(html, /aria-label="View Black mug front"/);
    assert.match(html, /aria-label="View Black mug detail"/);
    assert.match(html, /aria-label="Zoom product image"/);
  });

  it("keeps product, specifications, shipping, reviews and FAQ information distinct", () => {
    const html = renderToStaticMarkup(<MarketplaceProductDetail product={product} />);
    for (const label of ["Description", "Specifications", "Shipping &amp; Delivery", "Reviews", "FAQ"]) {
      assert.ok(html.includes(label), `${label} is visible`);
    }
    assert.match(html, /Ceramic/);
    assert.match(html, /No verified reviews yet/);
  });
});
