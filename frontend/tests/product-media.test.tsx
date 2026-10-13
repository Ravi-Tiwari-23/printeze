import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { productImageSource, resolveProductCrop } from "../lib/product-media";

describe("catalogue photo crops", () => {
  it("uses compressed local photographs while retaining optimization for seller uploads", () => {
    assert.deepEqual(productImageSource("/images/products/cap.png"), {src:"/images/products/optimized/cap.webp",unoptimized:true});
    assert.deepEqual(productImageSource("https://seller.example.com/photo.jpg"), {src:"https://seller.example.com/photo.jpg",unoptimized:false});
  });
  it("uses actual sheet row boundaries to exclude adjacent products", () => {
    const cap = resolveProductCrop("/images/products/catalog-sheet-core.png", {x:0,y:.5,width:.25,height:.25})!;
    assert.equal(cap.y, 628/1254);
    assert.equal(cap.y+cap.height, 912/1254);
    const gifts = resolveProductCrop("/images/products/catalog-sheet-specialty.png", {x:0,y:1/3,width:.25,height:1/3})!;
    assert.equal(gifts.y,360/1086);
    assert.equal(gifts.y+gifts.height,705/1086);
  });
  it("preserves supplied crops for other photographs or custom crop regions", () => {
    const crop={x:.1,y:.2,width:.4,height:.5};
    assert.equal(resolveProductCrop("/seller/photo.jpg",crop),crop);
    assert.equal(resolveProductCrop("/images/products/catalog-sheet-core.png",crop),crop);
    assert.equal(resolveProductCrop(undefined,undefined),undefined);
  });
});
