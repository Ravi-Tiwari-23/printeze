import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { SellerProductForm } from "../components/seller/product-form";
import { SellerProductList } from "../components/seller/product-list";

describe("seller product lifecycle", () => {
  it("shows owned product lifecycle state and edit action", () => {
    const html = renderToStaticMarkup(<SellerProductList products={[{ description: "", customizable: true, bulk_available: true, featured: false, preview_kind: "shirt", options: [], media: [], tags: [], collections: [], customization_config: {}, price_tiers: [], gift_options: {}, quote_threshold: 100, id: "p1", name: "Team shirt", slug: "team-shirt", status: "PENDING_REVIEW", starting_price: 299, category_name: "T-shirts" }]} />);
    assert.match(html, /PENDING_REVIEW/);
    assert.match(html, /\/seller\/products\/p1\/edit/);
  });

  it("limits creation to supplied approved categories", () => {
    const html = renderToStaticMarkup(<SellerProductForm categories={[{ id: "c1", name: "T-shirts" }]} />);
    assert.match(html, /Approved category/);
    assert.match(html, /T-shirts/);
    assert.match(html, /Create draft/);
  });
});
