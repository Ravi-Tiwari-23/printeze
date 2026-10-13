import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { ProductEditor } from "../components/editor/product-editor";
import { defaultTextLayer } from "../components/editor/design-canvas";
import type { Product } from "../lib/types";

function product(modes: Product["customization_config"]["modes"]): Product {
  return { id: "p1", slug: "shirt", name: "Custom shirt", description: "Shirt", starting_price: 299, category_name: "Apparel", customizable: true, bulk_available: true, featured: false, preview_kind: "shirt", options: [], media: [], tags: [], collections: [], customization_config: { modes }, price_tiers: [], gift_options: {}, quote_threshold: 500, variants: [], print_areas: [{ name: "Front", code: "front", description: "", view: "Front", position: { left: .2, top: .2, width: .6, height: .6 }, active: true }] };
}

describe("live product editor", () => {
  it("places new text within a configured normalized print area", () => {
    const bounds={left:.4,top:.3,width:.2,height:.3};
    const layer=defaultTextLayer("text",bounds);
    assert.ok(layer.x>=bounds.left && layer.x+layer.width<=bounds.left+bounds.width);
    assert.ok(layer.y>=bounds.top && layer.y+layer.height<=bounds.top+bounds.height);
    assert.ok(defaultTextLayer("canvas").x+defaultTextLayer("canvas").width<=1);
  });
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
  it("carries a supported product variant into the studio and rejects inactive variants", () => {
    const configured = { ...product(["TEXT"]), variants: [{id:"v1",sku:"BLACK-M",colour:"Black",size:"M",material:"Cotton",price_adjustment:0,stock_quantity:5,active:true},{id:"v2",sku:"RED-M",colour:"Red",size:"M",material:"Cotton",price_adjustment:0,stock_quantity:0,active:false}] };
    const selected = renderToStaticMarkup(<ProductEditor product={configured} initialVariantId="v1"/>);
    assert.match(selected, /value="v1" selected=""/);
    const inactive = renderToStaticMarkup(<ProductEditor product={configured} initialVariantId="v2"/>);
    assert.match(inactive, /value="" selected=""/);
  });
});
