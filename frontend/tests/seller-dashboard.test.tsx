import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { DashboardOverview } from "../components/seller/dashboard-overview";
import { SellerShell } from "../components/seller/seller-shell";

describe("seller dashboard", () => {
  it("renders the full seller navigation shell", () => {
    const html = renderToStaticMarkup(<SellerShell><p>Workspace</p></SellerShell>);
    for (const label of ["Overview", "Products", "Add product", "Orders", "Print jobs", "Categories"]) {
      assert.match(html, new RegExp(label));
    }
    assert.doesNotMatch(html, /href="\/seller\/(storefront|settings)"/);
  });

  it("renders supplied live metrics and a useful empty state", () => {
    const html = renderToStaticMarkup(<DashboardOverview initialData={{
      shop_name: "Live Prints", seller_status: "ACTIVE",
      products: { total: 0, draft: 0, pending_review: 0, published: 0, archived: 0 },
      orders: { total: 0, awaiting_action: 0, in_production: 0 },
      print_jobs: { total: 0, queued: 0, in_progress: 0 },
      low_stock_variants: 0, categories: { approved: 0, requested: 0 },
    }} />);
    assert.match(html, /Live Prints/);
    assert.match(html, /Your shop is ready for its first listing/);
    assert.doesNotMatch(html, /Loading live shop metrics/);
  });
});
