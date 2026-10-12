import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { PricingEditor } from "../components/seller/pricing-editor";

describe("seller pricing editor", () => {
  it("shows tier boundaries, promotion rules and standard preview quantities", () => {
    const html = renderToStaticMarkup(<PricingEditor tiers={[{ min_quantity: 10, max_quantity: 24, unit_price: 499, label: "Team" }]} promotions={[{ name: "Launch", discount_type: "PERCENTAGE", value: 20, active: true, stackable: false }]} />);
    assert.match(html, /10–24/);
    assert.match(html, /20% off/);
    assert.match(html, /1 · 2 · 5 · 10 · 25 · 50 · 100/);
  });
});
