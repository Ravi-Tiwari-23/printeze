import { renderToStaticMarkup } from "react-dom/server";
import React from "react";
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { ProductMockup } from "@/components/product-mockup";
import { ProductCustomizer } from "@/components/product-customizer";
import type { Product } from "@/lib/types";

const product: Product = {
  id: "product-1", slug: "custom-t-shirt", name: "Regular Cotton T-Shirt",
  description: "A custom cotton tee.", starting_price: 399, category_name: "Apparel",
  customizable: true, bulk_available: true, featured: true, preview_kind: "shirt",
  options: [{name:"Size",values:["S","M"]}], media: [{url:"/images/products/shirt.png",alt:"Shirt",role:"Front"}],
  tags: ["t shirt"], collections: ["bulk"],
  customization_config: {modes:["TEXT","ARTWORK_UPLOAD","DESIGN_SERVICE"],positions:["Front Center"],design_service_fee:299},
  price_tiers: [{min_quantity:25,max_quantity:49,unit_price:319,label:"25-49"}],
  gift_options: {enabled:true,packaging:["Standard","Premium Gift Box"]}, quote_threshold:500,
};

describe("product personalisation", () => {
  it("renders typed preview text immediately", () => {
    const html = renderToStaticMarkup(<ProductMockup kind="mug" text="Priyanshu" textColor="#123456"/>);
    assert.match(html, /Priyanshu/);
    assert.match(html, /#123456/);
  });

  it("renders backend configured modes and purchase journeys", () => {
    const html = renderToStaticMarkup(<ProductCustomizer product={product}/>);
    assert.match(html, /Add Text/);
    assert.match(html, /Upload Design/);
    assert.match(html, /Design It For Me/);
    assert.match(html, /Bulk \/ Business/);
    assert.match(html, /Gift/);
  });
});
