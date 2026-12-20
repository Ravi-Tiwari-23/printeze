import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { matchingCataloguePreviews } from "../lib/catalogue-preview";
import { heroSlides, HeroCarousel } from "../components/home/hero-carousel";
import { SiteFooter } from "../components/site-footer";
import { metadata as catalogueMetadata } from "../app/catalogue/page";
import { ProductCard } from "../components/product-card";
import { PurchasePanel } from "../components/marketplace/purchase-panel";
import { QuoteForm } from "../components/quote-form";
import { AnnouncementBar } from "../components/home/announcement-bar";
import { HelpFaq } from "../components/home/help-faq";
import CataloguePage from "../app/catalogue/page";
import sitemap from "../app/sitemap";
import type { Product } from "../lib/types";

describe("Phase 3 discovery", () => {
  it("keeps preview suggestions separate from live products", () => {
    const matches = matchingCataloguePreviews("printed mugs");
    assert.equal(matches[0]?.href, "/personalised-mugs");
    assert.ok(matches.every(item => !Object.hasOwn(item, "starting_price")));
    assert.deepEqual(matchingCataloguePreviews("unmatched-phrase"), []);
  });

  it("provides four navigable, accessible hero slides", () => {
    assert.equal(heroSlides.length, 4);
    assert.ok(heroSlides.every(item => item.href.startsWith("/") && item.alt.length > 0));
    const html = renderToStaticMarkup(<HeroCarousel/>);
    assert.match(html, /aria-label="Previous highlight"/);
    assert.match(html, /aria-label="Next highlight"/);
    assert.match(html, /Show highlight 4/);
    assert.match(html, /aria-label="Pause highlights"/);
  });

  it("keeps seller access in business footer and exposes non-indexed legal placeholders", () => {
    const html = renderToStaticMarkup(<SiteFooter/>);
    assert.match(html, /For Business.*Seller Login.*Become a Seller/);
    assert.match(html, /href="\/catalogue"/);
    assert.equal(catalogueMetadata.alternates?.canonical, "/catalogue");
  });

  it("labels demo API records and removes price and purchase actions", () => {
    const product = { id: "demo", slug: "example", name: "Example mug", description: "Example only", starting_price: 249, category_name: "Mugs", customizable: true, bulk_available: true, featured: false, preview_kind: "mug", options: [], media: [], tags: [], collections: [], customization_config: {}, price_tiers: [], gift_options: {}, quote_threshold: 500, is_demo: true } as Product;
    const card = renderToStaticMarkup(<ProductCard product={product}/>);
    const detail = renderToStaticMarkup(<PurchasePanel product={product}/>);
    assert.match(card, /Demo preview/);
    assert.match(card, /Not available to purchase/);
    assert.doesNotMatch(card, /₹249|>Customise</);
    assert.match(detail, /not an available listing/);
    assert.doesNotMatch(detail, /Starting at|Customise this product/);
    const quote = renderToStaticMarkup(<QuoteForm products={[product]}/>);
    assert.doesNotMatch(quote, /<option value="example"/);
    assert.match(quote, /No available bulk products/);
    assert.match(quote, /href="\/help"/);
  });

  it("offers one Help Center route and no unverified contact address", () => {
    const announcement = renderToStaticMarkup(<AnnouncementBar/>);
    const faq = renderToStaticMarkup(<HelpFaq/>);
    assert.match(announcement, /href="\/help"/);
    assert.doesNotMatch(announcement, /href="\/support\/chat"/);
    assert.doesNotMatch(faq, /mailto:/);
  });

  it("distinguishes a catalogue API outage from an empty catalogue", async () => {
    const originalFetch = globalThis.fetch;
    try {
      globalThis.fetch = async () => new Response("Unavailable", { status: 503 });
      const unavailable = renderToStaticMarkup(await CataloguePage());
      assert.match(unavailable, /Catalogue temporarily unavailable/);
      assert.doesNotMatch(unavailable, /No live products are available right now/);

      globalThis.fetch = async (input) => new Response(JSON.stringify(String(input).includes("/categories/") ? [] : { items: [], total: 0 }), { status: 200, headers: { "Content-Type": "application/json" } });
      const empty = renderToStaticMarkup(await CataloguePage());
      assert.match(empty, /No live products are available right now/);
      assert.doesNotMatch(empty, /Catalogue temporarily unavailable/);
    } finally { globalThis.fetch = originalFetch; }
  });

  it("includes products beyond the first catalogue page in the sitemap", async () => {
    const originalFetch = globalThis.fetch;
    try {
      globalThis.fetch = async (input) => {
        const page = Number(new URL(String(input)).searchParams.get("page") ?? "1");
        const items = page === 1 ? Array.from({ length: 100 }, (_, index) => ({ slug: `product-${index + 1}`, is_demo: false })) : [{ slug: "product-101", is_demo: false }, { slug: "demo-102", is_demo: true }];
        return new Response(JSON.stringify({ items, total: 102, page, page_size: 100 }), { status: 200, headers: { "Content-Type": "application/json" } });
      };
      const routes = await sitemap();
      assert.ok(routes.some(route => route.url.endsWith("/products/product-101")));
      assert.ok(!routes.some(route => route.url.endsWith("/products/demo-102")));
    } finally { globalThis.fetch = originalFetch; }
  });
});
