import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { PrintJobDetail } from "../components/seller/print-job-detail";
import { PrintJobList } from "../components/seller/print-job-list";

describe("seller print jobs", () => {
  it("renders status tabs, search, summaries and job links", () => {
    const html = renderToStaticMarkup(<PrintJobList initialJobs={[{ id: "job-1", order_id: "order-1", status: "NEW", quantity: 12, product_name: "Team shirt", variant: "Navy / L" }]} />);
    assert.match(html, /READY FOR PRODUCTION/); assert.match(html, /Search production work/); assert.match(html, /Team shirt/); assert.match(html, /Navy \/ L · 12 units/); assert.match(html, /seller\/print-jobs\/job-1/);
  });
  it("renders downloads, specification, transitions and problem reporting", () => {
    const html = renderToStaticMarkup(<PrintJobDetail initialJob={{ id: "job-1", order_id: "order-1", status: "NEW", quantity: 12, product_name: "Team shirt", next_statuses: ["DESIGN_REVIEW", "READY_FOR_PRODUCTION"], product: { name: "Team shirt" }, pricing: { total: "3588.00" }, design: { views: ["front"] }, events: [], assets: [{ id: "asset-1", view: "front", kind: "PRINT", dpi: 300, download_url: "/api/v1/seller/print-jobs/job-1/assets/asset-1" }] }} />);
    assert.match(html, /Production downloads/); assert.match(html, /front PRINT · 300 DPI/); assert.match(html, /Print specification/); assert.match(html, /Mark READY FOR PRODUCTION/); assert.match(html, /Report a problem/);
  });
});
