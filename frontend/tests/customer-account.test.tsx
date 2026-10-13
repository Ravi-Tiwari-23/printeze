import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { CustomerDashboard } from "../components/account/customer-dashboard";

describe("customer account dashboard", () => {
  it("provides live profile, address, order, design and wishlist sections", () => {
    const html = renderToStaticMarkup(<CustomerDashboard/>);
    for (const label of ["Profile", "Addresses", "Orders", "Saved designs", "Wishlist", "Sign out"]) {
      assert.match(html, new RegExp(label));
    }
  });
});
