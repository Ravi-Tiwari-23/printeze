import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { SellerProductForm } from "../components/seller/product-form";
import { SellerOrders } from "../components/seller/seller-orders";
import { toDesignDocument } from "../lib/design-api";
import { createDesignState } from "../components/editor/design-state";

describe("phase 3 seller marketplace", () => {
  it("offers category-aware product lifecycle fields", () => {
    const html = renderToStaticMarkup(<SellerProductForm categories={[{ id: "c1", name: "T-shirts", slug: "t-shirts" }]} />);
    for (const label of ["Approved category", "Product type", "Starting price", "Minimum quantity", "Customizable", "Create draft"]) assert.match(html, new RegExp(label));
  });

  it("renders assigned seller orders without exposing customer contact details", () => {
    const html = renderToStaticMarkup(<SellerOrders initialOrders={[{ id:"o1", status:"confirmed", created_at:"2026-10-13", product_name:"Team shirt", quantity:2, line_total:998, print_job_id:"j1", print_job_status:"NEW", shipping_city:"Jaipur", shipping_postcode:"302001" }]} />);
    for (const text of ["Team shirt", "Jaipur", "302001", "Open print job"]) assert.match(html, new RegExp(text));
    assert.doesNotMatch(html, /email|phone/i);
  });

  it("serializes the canvas state to the persisted production contract", () => {
    const state = createDesignState("p1", ["Front", "Back"]);
    const document = toDesignDocument(state);
    assert.equal(document.product_id, "p1");
    assert.deepEqual(document.canvases.map((canvas) => canvas.view), ["Front", "Back"]);
  });
});
