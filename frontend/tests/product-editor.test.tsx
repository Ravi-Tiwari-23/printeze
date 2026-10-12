import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { ProductEditor } from "../components/editor/product-editor";
import type { Product } from "../lib/types";

function product(modes: Product["customization_config"]["modes"]): Product {
  return { id: "p1", slug: "shirt", name: "Custom shirt", description: "Shirt", starting_price: 299, category_name: "Apparel", customizable: true, bulk_available: true, featured: false, preview_kind: "shirt", options: [], media: [], tags: [], collections: [], customization_config: { modes }, price_tiers: [], gift_options: {}, quote_threshold: 500, variants: [], print_areas: [{ name: "Front", code: "front", description: "", view: "Front", position: { left: .2, top: .2, width: .6, height: .6 }, active: true }] };
}

describe("live product editor", () => {
  it("shows controls allowed by product capabilities", () => {
    const html = renderToStaticMarkup(<ProductEditor product={product(["TEXT", "PHOTO"])} />);
    assert.match(html, /Add text/);
    assert.match(html, /Add image/);
    assert.match(html, /Front design canvas/);
  });

  it("hides image tools for text-only products", () => {
    const html = renderToStaticMarkup(<ProductEditor product={product(["TEXT"])} />);
    assert.match(html, /Add text/);
    assert.doesNotMatch(html, /Add image/);
  });
});
