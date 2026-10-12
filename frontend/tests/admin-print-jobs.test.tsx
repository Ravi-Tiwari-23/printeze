import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { PrintJobMonitor } from "../components/admin/print-job-monitor";

describe("admin print-job monitor", () => {
  it("renders marketplace ownership, filters, status and inspection actions", () => {
    const html = renderToStaticMarkup(<PrintJobMonitor adminKey="test" initialJobs={[{ id: "job-1", order_id: "order-1", seller_id: "seller-1", seller_name: "Jaipur Prints", product_name: "Team shirt", category_name: "T-shirts", status: "IN_PRODUCTION", quantity: 24 }]} />);
    assert.match(html, /Order reference/); assert.match(html, /Seller ID/); assert.match(html, /All statuses/); assert.match(html, /Jaipur Prints/); assert.match(html, /T-shirts/); assert.match(html, /IN PRODUCTION/); assert.match(html, /Inspect/);
  });
});
