import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { PrintJobMonitor } from "../components/admin/print-job-monitor";
import { ProductEditor } from "../components/editor/product-editor";
import { PurchasePanel } from "../components/marketplace/purchase-panel";
import { SellerShell } from "../components/seller/seller-shell";
import type { Product } from "../lib/types";

const product = { id: "p1", slug: "team-shirt", name: "Team shirt", description: "Custom team apparel", short_description: "Made for teams", starting_price: 499, category_name: "Apparel", bulk_available: true, customization_config: { modes: ["TEXT", "PHOTO"] }, variants: [], mockups: [], print_areas: [], price_tiers: [{ min_quantity: 10, max_quantity: null, unit_price: 399, label: "Team" }] } as Product;

describe("responsive marketplace structure", () => {
  it("provides labelled desktop and collapsible mobile seller navigation", () => {
    const html = renderToStaticMarkup(<SellerShell><h1>Workspace</h1></SellerShell>);
    assert.match(html, /<main class="seller-shell"/); assert.match(html, /aria-label="Seller portal"/); assert.match(html, /<details class="seller-mobile-nav"/); assert.match(html, /Seller menu/);
  });
  it("provides mobile editor disclosure, labelled canvas and layer controls", () => {
    const html = renderToStaticMarkup(<ProductEditor product={product} />);
    assert.match(html, /mobile-editor-tools/); assert.match(html, /Design tools/); assert.match(html, /role="application"/); assert.match(html, /Selected layer properties/); assert.match(html, /aria-live="polite"/);
  });
  it("keeps purchase actions grouped and inputs explicitly described", () => {
    const html = renderToStaticMarkup(<PurchasePanel product={product} />);
    assert.match(html, /aria-label="Purchase options"/); assert.match(html, /mobile-purchase-actions/); assert.match(html, /aria-describedby="delivery-pin-help"/); assert.match(html, /Secure artwork/);
  });
  it("makes wide admin data keyboard-scrollable with text statuses", () => {
    const html = renderToStaticMarkup(<PrintJobMonitor adminKey="test" initialJobs={[{ id: "j1", order_id: "o1", seller_name: "Campus Prints", product_name: "Team shirt", status: "QUALITY_CHECK", quantity: 20 }]} />);
    assert.match(html, /tabindex="0"/); assert.match(html, /<caption class="sr-only"/); assert.match(html, /QUALITY CHECK/); assert.match(html, /status-text/);
  });
});
