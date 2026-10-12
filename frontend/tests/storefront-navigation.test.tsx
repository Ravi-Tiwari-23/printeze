import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { ProductCard } from "../components/product-card";
import type { Product } from "../lib/types";

const product = {
  id: "p1", slug: "custom-shirt", name: "Custom shirt", description: "Printed shirt", starting_price: 499,
  category_name: "Apparel", customizable: true, bulk_available: false, featured: true, preview_kind: "shirt",
  options: [], media: [], tags: [], collections: [], customization_config: {}, price_tiers: [], gift_options: {}, quote_threshold: 100,
} as Product;

describe("storefront navigation", () => {
  it("exposes the approved labels through working routes", async () => {
    const navigation = await import("../lib/storefront-navigation").catch(() => null);
    assert.ok(navigation, "storefront navigation module should exist");

    assert.deepEqual(navigation.primaryNavigation.map((item) => item.label), [
      "All Products", "Personalised Gifts", "Apparel", "Drinkware", "Printing Services",
      "Corporate", "Schools & Colleges", "Design Your Own", "Bulk Orders",
    ]);
    assert.ok(navigation.primaryNavigation.every((item) => item.href.startsWith("/")));
  });

  it("uses the canonical product route even when media is missing", () => {
    const html = renderToStaticMarkup(<ProductCard product={product} />);

    assert.match(html, /href="\/products\/custom-shirt"/);
    assert.match(html, /aria-label="Custom shirt image unavailable"/);
  });
});
