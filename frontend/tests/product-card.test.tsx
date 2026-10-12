import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { ProductCard } from "../components/product-card";
import type { Product } from "../lib/types";

function product(compareAtPrice: number | null): Product {
  return { id: "p1", slug: "shirt", name: "Custom shirt", description: "Printed shirt", starting_price: 600, compare_at_price: compareAtPrice,
    category_name: "Apparel", customizable: true, bulk_available: false, featured: true, preview_kind: "shirt", options: [], media: [], tags: [], collections: [],
    customization_config: {}, price_tiers: [], gift_options: {}, quote_threshold: 100, seller: { id: "s1", shop_name: "Campus Prints", city: "Jaipur", state: "Rajasthan" } };
}

describe("reference product card", () => {
  it("shows seller and a discount derived from real prices", () => {
    const html = renderToStaticMarkup(<ProductCard product={product(800)}/>);
    assert.match(html, /Campus Prints/);
    assert.match(html, /25% off/i);
    assert.match(html, /₹600/);
    assert.match(html, /₹800/);
  });

  it("does not show a discount without a higher comparison price", () => {
    const html = renderToStaticMarkup(<ProductCard product={product(null)}/>);
    assert.doesNotMatch(html, /% off/i);
  });
});
