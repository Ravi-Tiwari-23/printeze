import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { NotificationCenter } from "../components/notification-center";
import { ProductEditor } from "../components/editor/product-editor";
import { MarketplaceProductDetail } from "../components/marketplace/product-detail";
import { PrintJobList } from "../components/seller/print-job-list";
import type { Product } from "../lib/types";

const campusProduct = { id: "p-campus", slug: "campus-shirt", name: "Campus shirt", description: "Custom campus event shirt", short_description: "Made by Campus Prints", starting_price: 399, category_name: "T-shirts", customizable: true, bulk_available: true, featured: true, preview_kind: "shirt", options: [], media: [{ url: "/images/products/shirt.png", alt: "Campus shirt front", role: "Front" }], mockups: [{ id: "m1", variant_id: null, view: "Front", colour: "Navy", image_url: "/images/products/shirt.png", sort_order: 0 }], tags: [], collections: [], customization_config: { modes: ["TEXT", "PHOTO", "LOGO"] }, price_tiers: [{ min_quantity: 25, max_quantity: 49, unit_price: 319, label: "Campus" }], gift_options: {}, quote_threshold: 500, variants: [{ id: "v1", sku: "CAMPUS-NAVY-L", colour: "Navy", size: "L", material: "Cotton", price_adjustment: 0, stock_quantity: 100, active: true }], print_areas: [], seller: { id: "seller-campus", shop_name: "Campus Prints", city: "Jaipur", state: "Rajasthan" } } as Product;

describe("marketplace scenarios", () => {
  it("connects discovery, customization and bulk-price purchase routes", () => {
    const detail = renderToStaticMarkup(<MarketplaceProductDetail product={campusProduct} related={[]} />);
    assert.match(detail, /Campus Prints/); assert.match(detail, /products\/campus-shirt\/customize/); assert.match(detail, /25/);
    const editor = renderToStaticMarkup(<ProductEditor product={campusProduct} />);
    assert.match(editor, /Add text/); assert.match(editor, /Add image/); assert.match(editor, /design canvas/);
  });
  it("connects confirmed work to seller operations and customer notifications", () => {
    const jobs = renderToStaticMarkup(<PrintJobList initialJobs={[{ id: "job-campus", order_id: "order-campus", status: "NEW", quantity: 25, product_name: "Campus shirt", variant: "Navy / L" }]} />);
    assert.match(jobs, /Campus shirt/); assert.match(jobs, /seller\/print-jobs\/job-campus/); assert.match(jobs, /NEW/);
    const notices = renderToStaticMarkup(<NotificationCenter initialItems={[{ id: "n1", kind: "ORDER_CONFIRMED", title: "Your order is confirmed", body: "Order order-campus is now in production.", data: { url: "/account/orders/order-campus" }, read: false }]} />);
    assert.match(notices, /Your order is confirmed/); assert.match(notices, /account\/orders\/order-campus/);
  });
});
