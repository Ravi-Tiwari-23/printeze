import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { HomePage } from "../components/home-page";
import type { Category, Product } from "../lib/types";

const products = [{
  id: "p1", slug: "custom-shirt", name: "Premium Custom T-Shirt", description: "A premium cotton tee.", short_description: "Made to customise",
  starting_price: 549, compare_at_price: 799, category_name: "Apparel", category_slug: "apparel", customizable: true, bulk_available: true,
  featured: true, preview_kind: "shirt", options: [], media: [{ url: "/images/products/shirt.png", alt: "White custom T-shirt", role: "Front" }],
  tags: [], collections: [], customization_config: {}, price_tiers: [], gift_options: {}, quote_threshold: 100,
  seller: { id: "s1", shop_name: "Campus Prints", city: "Jaipur", state: "Rajasthan" },
}] as Product[];
const categories = [{ id: "c1", name: "Apparel", slug: "apparel", description: "Custom clothing", parent_id: null, image_url: null }] as Category[];

describe("reference homepage", () => {
  it("renders the approved hierarchy using live catalogue data", () => {
    const html = renderToStaticMarkup(<HomePage products={products} categories={categories} collections={[]} solutions={[]}/>);

    assert.match(html, /Your Ideas/);
    assert.match(html, /Our Prints/);
    assert.match(html, /Personalised T-shirts, mugs, gifts, ID cards, corporate merchandise and more/);
    assert.match(html, /Start Customising/);
    assert.match(html, /Shop All Products/);
    assert.match(html, /href="\/category\/apparel"/);
    assert.match(html, /Bestselling Custom Products/);
    assert.match(html, /Bulk Order Solutions/);
    assert.match(html, /Design Your Own/);
    assert.match(html, /Frequently Asked Questions/);
    assert.doesNotMatch(html, /10,000\+/);
    assert.doesNotMatch(html, /Free shipping on orders over/);
  });

  it("renders honest empty states when catalogue data is unavailable", () => {
    const html = renderToStaticMarkup(<HomePage products={[]} categories={[]} collections={[]} solutions={[]}/>);
    assert.match(html, /Products are being prepared/);
    assert.match(html, /Categories are being prepared/);
  });
});
