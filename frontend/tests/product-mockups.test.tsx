import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { MockupEditor } from "../components/seller/mockup-editor";
import { VariantEditor } from "../components/seller/variant-editor";

describe("seller variants and mockups", () => {
  it("renders variant inventory attributes", () => {
    const html = renderToStaticMarkup(<VariantEditor variants={[{ sku: "TS-BLK-M", colour: "Black", size: "M", material: "Cotton", stock_quantity: 12 }]} />);
    assert.match(html, /TS-BLK-M/);
    assert.match(html, /12 in stock/);
  });

  it("renders colour-specific multi-view mockups", () => {
    const html = renderToStaticMarkup(<MockupEditor mockups={[{ view: "Front", colour: "Black", image_url: "/images/products/shirt.png" }, { view: "Back", colour: "Black", image_url: "/images/products/shirt-detail.png" }]} />);
    assert.match(html, /Front/);
    assert.match(html, /Back/);
    assert.match(html, /Black/);
  });
});
